import socket, threading, time
from types import SimpleNamespace
import beatapi_magi_2_5 as c
import unittest, json
from unittest.mock import patch, MagicMock


def task(state, **kwargs):
    return dict(
        data=dict(
            id="task_demo",
            task_kind="video",
            capability_id=c.MODEL,
            status=state,
            **kwargs,
        )
    )


def response(status, body):
    r = MagicMock(status=status)
    r.read.return_value = json.dumps(body).encode()
    return r


opts = dict(
    confirm_beta_paid=True, api_key="offline-marker", request_id="test-request-id-123"
)
done = task("succeeded", output={"url": "https://media.beatapi.io/demo.mp4"})


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.net = patch.object(c.http.client, "HTTPSConnection")
        self.conn = self.net.start().return_value
        self.addCleanup(self.net.stop)

    def test_poll_interval(self):
        self.assertEqual(c._parse(task("queued"), None)["delay"], 8)
        for value in [1, 8, 600]:
            body = task("processing", poll_after_seconds=value)
            self.assertEqual(c._parse(body, None)["delay"], value)
        for value in [None, 0, -1, 1.5, 601, False, "8"]:
            with self.subTest(value=value), self.assertRaisesRegex(
                c.MagiError, "Invalid polling interval"
            ):
                c._parse(task("queued", poll_after_seconds=value), None)

    def test_beta(self):
        self.assertEqual(c.MODEL, "magi-2.5-beta")
        self.assertFalse(hasattr(c, "compare"))
        self.assertEqual(
            c.plan("boat")["request"],
            dict(
                prompt="boat",
                model=c.MODEL,
                duration=5,
                resolution="1080p",
                aspect_ratio="16:9",
                generate_audio=True,
            ),
        )
        refs = {}
        for key, limit in dict(
            reference_images=10, reference_videos=5, reference_audios=5
        ).items():
            refs[key] = ["https://example.org/asset"] * limit
            for invalid in [
                None,
                [],
                refs[key] + refs[key][:1],
                ["http://host"],
                ["https://a:b@host"],
                ["https:///path"],
            ]:
                with self.assertRaises(c.MagiError):
                    c.generate("boat", **opts, **{key: invalid})
        for bad in [
            dict(seed=1),
            dict(images=[]),
            dict(model="magi-2"),
            dict(confirm_paid=True),
            dict(generate_audio=False),
            dict(aspect_ratio="9:9"),
            dict(resolution="720p"),
        ]:
            with self.assertRaises(c.MagiError):
                c.generate("boat", **opts, **bad)
        with self.assertRaises(c.MagiError):
            c.plan("🌸" * 15001)
        self.conn.request.assert_not_called()
        urls = ["https://example.org/video1", "https://example.org/video2"]
        self.conn.getresponse.return_value = response(
            201,
            task(
                "succeeded", output={"media": [dict(type="video", url=x) for x in urls]}
            ),
        )
        actual = c.generate("🌸" * 15000, 30, aspect_ratio="21:9", **refs, **opts)
        self.assertEqual(actual["task"]["urls"], urls)
        self.assertEqual(
            json.loads(self.conn.request.call_args.args[2]),
            dict(
                model=c.MODEL,
                prompt="🌸" * 15000,
                duration=30,
                resolution="1080p",
                aspect_ratio="21:9",
                generate_audio=True,
                **refs,
            ),
        )
        self.conn.request.assert_called_once()

    def test_preview(self):
        for flag in [1, None, False, "true"]:
            self.assertTrue(c.generate("boat", confirm_beta_paid=flag)["dryRun"])
        for text, d in [(" ", 8), ("x", 3), ("x", 31), ("x", 4.5)]:
            with self.assertRaises(c.MagiError):
                c.plan(text, d)
        with self.assertRaises(c.MagiError):
            c.poll("../bad", api_key="offline")
        with self.assertRaises(c.MagiError):
            c.generate("boat", confirm_beta_paid=True)
        self.conn.request.assert_not_called()

    @patch.object(c.time, "sleep")
    def test_paid_mock(self, sleep):
        self.conn.getresponse.side_effect = [
            response(201, task("queued", poll_after_seconds=3)),
            response(200, done),
        ]
        self.assertEqual(
            c.generate("boat", **opts)["task"]["url"],
            done["data"]["output"]["url"],
        )
        sleep.assert_called_once_with(3)
        send, get = self.conn.request.call_args_list
        self.assertEqual(send.args[:2], ("POST", "/v1/videos/tasks"))
        self.assertEqual(json.loads(send.args[2]), c.plan("boat")["request"])
        self.assertEqual(send.args[3]["Idempotency-Key"], opts["request_id"])
        self.assertEqual(get.args, ("GET", "/v1/tasks/task_demo"))

    @patch.object(c.time, "sleep")
    def test_cutoff(self, sleep):
        self.conn.getresponse.return_value = response(200, task("processing"))
        with self.assertRaisesRegex(c.MagiError, "limit"):
            c.poll("task_demo", api_key="offline")
        self.assertEqual(self.conn.request.call_count, 60)

    def test_stop(self):
        for t in [
            None,
            {},
            task("failed", error_message=opts["api_key"]),
            task("editing"),
            task("queued", model="magi-2"),
            task(
                "succeeded", output={"media": [{"type": "video", "url": "http://bad"}]}
            ),
            task("succeeded"),
            task("succeeded", output={"url": "http://bad"}),
            task("queued", poll_after_seconds=-1),
        ]:
            self.conn.getresponse.return_value = response(200, t)
            with self.assertRaises(c.MagiError) as e:
                c.poll("task_demo", api_key="offline")
            self.assertNotIn(opts["api_key"], str(e.exception))
        for code in [302, 401, 402, 409, 429, 503]:
            self.conn.getresponse.return_value = response(code, {})
            with self.assertRaisesRegex(c.MagiError, str(code)):
                c.generate("boat", **opts)
        self.conn.getresponse.side_effect = OSError(opts["api_key"])
        with self.assertRaisesRegex(c.MagiError, "Transport"):
            c.generate("boat", **opts)


class DeadlineTests(unittest.TestCase):
    """Use the real HTTP parser on a private socket pair, without DNS or TLS."""

    def check_interrupted(self, mode):
        client, peer = socket.socketpair()
        self.addCleanup(client.close)
        self.addCleanup(peer.close)
        send_log = []
        stopped = threading.Event()
        clock = SimpleNamespace(monotonic=lambda: time.monotonic() + clock.jump, jump=0)
        clock.sleep = lambda seconds: setattr(clock, "jump", seconds + 0.75)

        def connect(conn):
            conn.sock = client
            client.settimeout(conn.timeout)

        def stream():
            try:
                peer.settimeout(2)
                send_log.append(peer.recv(8192).split(b" ", 1)[0])
                data = json.dumps(done).encode()
                headers = (
                    b"HTTP/1.1 200 OK\r\nConnection: close\r\nContent-Length: "
                    + str(len(data)).encode()
                    + b"\r\n\r\n"
                )
                if mode == "silent":
                    peer.recv(1)
                elif mode == "headers":
                    for byte in headers:
                        time.sleep(0.03)
                        peer.sendall(bytes([byte]))
                else:
                    peer.sendall(headers)
                    for i in range(0, len(data), 6):
                        time.sleep(0.04)
                        peer.sendall(data[i : i + 6])
            except (BrokenPipeError, ConnectionResetError):
                pass
            finally:
                stopped.set()

        thread = threading.Thread(target=stream, daemon=True)
        thread.start()
        start = time.monotonic()
        with (
            patch.object(c, "time", clock),
            patch.object(c.http.client.HTTPSConnection, "connect", connect),
        ):
            with self.assertRaisesRegex(c.MagiError, "task_demo.*limit"):
                c.poll("task_demo", api_key="offline", initial_delay=599)
        elapsed = time.monotonic() - start
        self.assertLess(elapsed, 0.8)
        self.assertTrue(
            stopped.wait(0.3), "caller returned without interrupting the socket"
        )
        thread.join(0.5)
        self.assertEqual(send_log, [b"GET"])

    def test_trickled_body(self):
        self.check_interrupted("body")

    def test_trickled_headers(self):
        self.check_interrupted("headers")

    def test_no_response(self):
        self.check_interrupted("silent")

    def test_exact_boundary_rejects_late_success(self):
        clock = MagicMock()
        clock.monotonic.return_value = 0

        def finish():
            clock.monotonic.return_value = 600
            return done["data"]

        with (
            patch.object(c, "time", clock),
            patch.object(c.http.client, "HTTPSConnection") as net,
        ):
            with self.assertRaisesRegex(c.MagiError, "task_demo.*limit"):
                c.poll("task_demo", api_key="offline", initial_delay=600)
            net.assert_not_called()
            clock.sleep.side_effect = lambda seconds: setattr(
                clock.monotonic, "return_value", seconds
            )
            net.return_value.getresponse.return_value = response(200, done)
            with patch.object(c, "_parse", side_effect=lambda *_: finish()):
                with self.assertRaisesRegex(c.MagiError, "task_demo.*limit"):
                    c.poll("task_demo", api_key="offline", initial_delay=599)
            net.return_value.request.assert_called_once()

    def test_late_connect_cannot_submit_paid_task(self):
        release, closed = threading.Event(), threading.Event()
        with (
            patch.object(c, "_REQUEST_SECONDS", 0.15),
            patch.object(c.http.client, "HTTPSConnection") as net,
        ):
            net.return_value.connect.side_effect = lambda: release.wait(2)
            net.return_value.close.side_effect = closed.set
            start = time.monotonic()
            try:
                with self.assertRaisesRegex(c.MagiError, "Request time limit"):
                    c.generate("boat", **opts)
                self.assertLess(time.monotonic() - start, 0.8)
            finally:
                release.set()
            self.assertTrue(closed.wait(1))
            net.return_value.request.assert_not_called()
