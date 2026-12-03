
import json
import logging
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from src.config import settings
from src.publisher.buffer import FlowBuffer
from src.publisher.http_publisher import HTTPFlowPublisher


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)


class MockHandler(BaseHTTPRequestHandler):
    status_code = 200
    received_flows = []

    def do_POST(self):
        content_length = int(self.headers["Content-Length"])
        body = self.rfile.read(content_length)

        payload = json.loads(body)
        MockHandler.received_flows.extend(payload["flows"])

        self.send_response(MockHandler.status_code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()

        self.wfile.write(
            json.dumps({"message": "Test response"}).encode()
        )

    def log_message(self, format, *args):
        pass


def main():
    server = ThreadingHTTPServer(
        ("127.0.0.1", 8000),
        MockHandler,
    )

    server_thread = Thread(target=server.serve_forever)
    server_thread.start()

    buffer = FlowBuffer(max_size=settings.buffer_max_size)

    publisher = HTTPFlowPublisher(
        backend_url=settings.backend_url,
        request_timeout=settings.request_timeout,
        max_retries=2,
        initial_delay=0,
    )

    try:
        # TEST 1 : Envoi réussi
        print("\n--- TEST 1 : Envoi réussi ---")

        buffer.put({
            "flow_sequence": 1,
            "src_ip": "192.168.1.10",
        })

        result = publisher.send_from_buffer(
            buffer,
            batch_size=settings.batch_size,
        )

        print("Résultat :", result)
        print("Buffer :", buffer.get_stats())
        print("Flows reçus :", MockHandler.received_flows)

        # TEST 2 : Échec du serveur
        print("\n--- TEST 2 : Échec du serveur ---")

        MockHandler.status_code = 500

        buffer.put({
            "flow_sequence": 2,
            "src_ip": "192.168.1.20",
        })

        result = publisher.send_from_buffer(
            buffer,
            batch_size=settings.batch_size,
        )

        print("Résultat :", result)
        print("Buffer :", buffer.get_stats())

    finally:
        publisher.close()
        server.shutdown()
        server.server_close()
        server_thread.join()


if __name__ == "__main__":
    main()
