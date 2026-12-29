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
    confirm_paid=True, api_key="offline-marker", request_id="test-request-id-123"
)
done = task("succeeded", output={"url": "https://media.beatapi.io/demo.mp4"})


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.net = patch.object(c.http.client, "HTTPSConnection")
        self.conn = self.net.start().return_value
        self.addCleanup(self.net.stop)

    def test_migration(self):
        draft = c.plan("boat")
        self.assertEqual(draft["brief"], draft["baseline"]["request"]["prompt"])
        self.conn.request.assert_not_called()
        self.conn.getresponse.side_effect = [response(201, done), response(200, done)]
        paid = c.compare("boat", **opts)
        resumed = c.poll("task_demo", api_key="offline")
        for result in (draft, paid, resumed):
            self.assertEqual(
                set(result["target"]), {"name", "status", "verifyBeforeMigration"}
            )
            self.assertEqual(result["target"]["name"], "MAGI-2.5")
            self.assertEqual(result["target"]["status"], "coming_soon")
            self.assertEqual(result["baseline"]["model"], c.MODEL)
        self.assertEqual(
            [item.args[0] for item in self.conn.request.call_args_list], ["POST", "GET"]
        )
        body = json.loads(self.conn.request.call_args_list[0].args[2])
        self.assertEqual(body, draft["baseline"]["request"])

    def test_preview(self):
        for flag in [1, None, False, "true"]:
            self.assertTrue(c.compare("boat", confirm_paid=flag)["dryRun"])
        for text, d in [(" ", 8), ("x", 3), ("x", 31), ("x", 4.5)]:
            with self.assertRaises(c.MagiError):
                c.plan(text, d)
        with self.assertRaises(c.MagiError):
            c.poll("../bad", api_key="offline")
        with self.assertRaises(c.MagiError):
            c.compare("boat", confirm_paid=True)
        self.conn.request.assert_not_called()

    @patch.object(c.time, "sleep")
    def test_paid_mock(self, sleep):
        self.conn.getresponse.side_effect = [
            response(201, task("queued", poll_after_seconds=3)),
            response(200, done),
        ]
        self.assertEqual(
            c.compare("boat", **opts)["baseline"]["task"]["url"],
            done["data"]["output"]["url"],
        )
        sleep.assert_called_once_with(3)
        send, get = self.conn.request.call_args_list
        self.assertEqual(send.args[:2], ("POST", "/v1/videos/tasks"))
        self.assertEqual(
            json.loads(send.args[2]), c.plan("boat")["baseline"]["request"]
        )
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
                c.compare("boat", **opts)
        self.conn.getresponse.side_effect = OSError(opts["api_key"])
        with self.assertRaisesRegex(c.MagiError, "Transport"):
            c.compare("boat", **opts)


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
                    c.compare("boat", **opts)
                self.assertLess(time.monotonic() - start, 0.8)
            finally:
                release.set()
            self.assertTrue(closed.wait(1))
            net.return_value.request.assert_not_called()
