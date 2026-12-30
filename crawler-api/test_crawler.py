"""Exercise the API without contacting a website or a corpus service."""

import unittest
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from crawl import MAX_BYTES, Fetcher
from main import create_app

ORIGIN = "https://papers.example"


class CrawlTest(unittest.TestCase):
    def setUp(self):
        self.requests = []
        self.robots = httpx.Response(200, text="User-agent: *\nDisallow: /private\n")
        fetcher = Fetcher({ORIGIN}, transport=httpx.MockTransport(self.respond))
        self.client = TestClient(create_app(fetcher))
        self.addCleanup(self.client.close)
        pause = patch("crawl.sleep")
        self.sleep = pause.start()
        self.addCleanup(pause.stop)

    def respond(self, request):
        path = request.url.path
        self.requests.append(path)
        if path == "/robots.txt":
            return self.robots
        if path == "/redirect":
            return httpx.Response(302, headers={"location": "/destination"})
        if path == "/timeout":
            raise httpx.ReadTimeout("timeout")
        if path == "/pdf":
            return httpx.Response(200, headers={"content-type": "application/pdf"})
        if path == "/huge":
            return httpx.Response(200, content=b"a" * (MAX_BYTES + 1))
        return httpx.Response(
            200,
            headers={"content-type": "text/html; charset=utf-8"},
            text="""
            <head><base href="/archive/"><title>Proceedings</title></head>
            <body>Read <script>hidden()</script>
            <a href="one#summary">Paper 1</a>
            <a href="../archive/one">Same paper</a>
            <a href="https://elsewhere.example/p">Cross-host reference</a>
            <a href="#here">Here</a><a href="mailto:chair@example.org">Contact</a>
            <a href="http://[broken">Malformed</a></body>""",
        )

    def enqueue(self, path, score=1):
        response = self.client.post(
            "/internal/frontier", json={"url": ORIGIN + path, "score": score}
        )
        self.assertEqual(response.status_code, 202)

    def run_worker(self, budget=1):
        return self.client.post("/internal/crawl", params={"budget": budget}).json()

    def pop(self):
        return self.client.post("/internal/pages/pop")

    def test_priority_fifo_budget_and_empty(self):
        for path, score in [("/last", 1), ("/first", 2), ("/second", 2)]:
            self.enqueue(path, score)
        self.assertEqual(self.run_worker(2), {"processed": 2, "stop": "budget"})
        self.assertEqual(self.requests, ["/robots.txt", "/first", "/second"])
        self.assertTrue(self.sleep.called)
        self.assertEqual(self.run_worker(3), {"processed": 1, "stop": "frontier_empty"})
        self.assertEqual(
            [self.pop().json()["url"] for _ in range(3)],
            [ORIGIN + p for p in ("/first", "/second", "/last")],
        )
        self.assertEqual(self.pop().status_code, 204)

    def test_corpus_must_readmit_links(self):
        self.enqueue("/papers")
        self.assertEqual(self.run_worker(5)["processed"], 1)
        page = self.pop().json()
        self.assertEqual(page["title"], "Proceedings")
        self.assertIn("Read", page["text"])
        self.assertNotIn("hidden", page["text"])
        self.assertEqual(
            page["links"],
            [
                {"url": ORIGIN + "/archive/one", "anchor": "Paper 1"},
                {"url": ORIGIN + "/archive/one", "anchor": "Same paper"},
                {
                    "url": "https://elsewhere.example/p",
                    "anchor": "Cross-host reference",
                },
            ],
        )
        self.assertEqual(self.requests, ["/robots.txt", "/papers"])
        self.enqueue("/archive/one", 0.8)
        self.run_worker()
        self.assertEqual(self.requests[-1], "/archive/one")

    def test_limits_and_failures(self):
        for path in ["/private", "/redirect", "/timeout", "/pdf", "/huge", "/ok"]:
            self.enqueue(path)
        self.assertEqual(self.run_worker(6)["processed"], 6)
        self.assertEqual(self.pop().json()["error"], "robots denied")
        self.assertEqual(self.pop().json()["links"][0]["url"], ORIGIN + "/destination")
        self.assertNotIn("/destination", self.requests)
        self.assertNotIn("/private", self.requests)
        for error in ["ReadTimeout", "expected HTML", "response too large"]:
            self.assertEqual(self.pop().json()["error"], error)
        self.assertEqual(self.pop().json()["status"], 200)

    def test_unreachable_robots_and_unconfigured_origin(self):
        self.robots = httpx.Response(503)
        self.enqueue("/paper")
        self.client.post(
            "/internal/frontier", json={"url": "https://other.example", "score": 0}
        )
        self.run_worker(2)
        self.assertEqual(self.requests, ["/robots.txt"])
        self.assertEqual(self.pop().json()["error"], "robots unavailable")
        self.assertEqual(self.pop().json()["error"], "unconfigured origin")

    def test_backpressure_preserves_next_url(self):
        for i in range(51):
            self.enqueue(f"/private/{i}")
        self.run_worker(50)
        self.assertEqual(self.run_worker(), {"processed": 0, "stop": "pages_full"})
        self.pop()
        self.assertEqual(self.run_worker()["processed"], 1)
        self.assertEqual(
            [self.pop().json()["url"] for _ in range(50)][-1], ORIGIN + "/private/50"
        )

    def test_bad_inputs(self):
        for url in ["file:///tmp/x", "https://user:secret@example.org"]:
            result = self.client.post(
                "/internal/frontier", json={"url": url, "score": 1}
            )
            self.assertEqual(result.status_code, 422)
        self.assertEqual(self.client.post("/internal/crawl?budget=0").status_code, 422)
