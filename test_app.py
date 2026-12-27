"""Integration suite. Requires local MongoDB or an explicit TEST_MONGODB_URL."""

import io, json, os, unittest, uuid
from unittest.mock import patch
from docx import Document
import httpx
from fastapi.testclient import TestClient


class Studio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.env = patch.dict(
            os.environ,
            dict(
                MONGODB_URL=os.getenv("TEST_MONGODB_URL", "mongodb://127.0.0.1:27017"),
                DB_NAME="test_aihire_" + uuid.uuid4().hex,
                COOKIE_SECURE="true",
                AI_ORDER="groq,gemini,openrouter",
                GROQ_API_KEY="mock",
                GEMINI_API_KEY="mock",
                OPENROUTER_API_KEY="mock",
                DAILY_PROVIDER_CAP="2",
            ),
        )
        cls.env.start()
        from server import main

        cls.main = main
        assert main.db.name == os.environ["DB_NAME"]
        cls.ctx = TestClient(
            main.app, base_url="https://testserver", headers={"X-AIHire": "1"}
        )
        cls.ctx.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.ctx.__exit__(None, None, None)
        cls.main.db.client.drop_database(cls.main.db.name)
        cls.env.stop()

    def setUp(self):
        self.main.limits.clear()
        self.main.ai.cooldown.clear()
        self.main.ai.cache.clear()
        self.c = self.ctx
        self.c.cookies.clear()
        self.creds = dict(
            email=uuid.uuid4().hex + "@example.com", password="example-123"
        )
        self.assertEqual(
            self.c.post(
                "/api/signup", json=dict(name="Tester", **self.creds)
            ).status_code,
            200,
        )
        self.setup = dict(
            role="Backend Developer", count=3, level="Medium", mode="Mixed", cloud=True
        )
        self.finish = dict(
            role="Backend Developer",
            key=uuid.uuid4().hex,
            questions=["Why?"],
            answers=["I chose Python because of its libraries."],
        )

    def test_ownership(self):
        f = io.BytesIO()
        d = Document()
        d.add_paragraph(
            "Skills Python Java Git SQL. Education and Projects. Experience in development."
        )
        d.save(f)
        self.assertEqual(
            self.c.post(
                "/api/resume", files={"file": ("test.docx", f.getvalue())}
            ).status_code,
            200,
        )
        req = dict(role="Software Engineer", job="Python Docker")
        self.assertIn(
            "Python",
            self.c.post("/api/scan", json=req).json()["match"]["matched_skills"],
        )
        rid = self.c.post("/api/finish", json=self.finish).json()["id"]
        self.c.post("/api/logout", json={})
        self.assertEqual(self.c.get("/api/history").status_code, 401)
        self.c.post(
            "/api/signup",
            json=dict(name="Other", email="another@example.com", password="another123"),
        )
        self.assertEqual(self.c.get("/api/history/" + rid).status_code, 404)
        self.assertEqual(self.c.get("/api/history").json(), [])
        self.assertEqual(self.c.post("/api/scan", json=req).status_code, 422)
        self.assertEqual(
            self.c.request("DELETE", "/api/me", json=self.creds).status_code, 403
        )
        self.assertEqual(self.c.post("/api/login", json=self.creds).status_code, 200)
        self.assertEqual(
            self.c.request("DELETE", "/api/me", json=self.creds).status_code, 200
        )
        self.assertEqual(self.c.get("/api/me").status_code, 401)
        self.assertIsNone(self.main.db.interview_reports.find_one({"_id": rid}))

    def test_cooldown_cache_and_cap(self):
        def response(status, content=""):
            return httpx.Response(
                status,
                request=httpx.Request("POST", "https://example.org"),
                json={"choices": [{"message": {"content": content}}]},
            )

        success = lambda: response(200, json.dumps(dict(questions=["a", "b", "c"])))
        with patch(
            "server.ai.httpx.post",
            side_effect=[
                response(429),
                response(200, "bad"),
                success(),
                response(503),
                success(),
            ],
        ) as post:
            for level in ["Medium", "Medium", "Hard", "Easy"]:
                row = self.c.post(
                    "/api/start", json={**self.setup, "level": level}
                ).json()
                self.assertEqual(
                    row["source"], "openrouter" if level != "Easy" else "local"
                )
            self.assertEqual(post.call_count, 5)
            self.assertEqual(
                self.c.get("/api/me").json()["usage"],
                dict(groq=1, gemini=2, openrouter=2),
            )

    def test_offline(self):
        with patch(
            "server.ai.httpx.post", side_effect=httpx.ReadTimeout("timeout")
        ) as post:
            self.assertEqual(
                self.c.post("/api/start", json=self.setup).json()["source"], "local"
            )
            self.assertEqual(post.call_count, 3)
            for _ in range(2):
                rid = self.c.post("/api/finish", json=self.finish).json()["id"]
            self.assertEqual(len(self.c.get("/api/history").json()), 1)
            self.assertIsNone(self.c.get("/api/history/" + rid).json()["overallScore"])
            self.assertEqual(post.call_count, 3)

    def test_score(self):
        out = dict(
            technicalScore=70,
            communicationScore=90,
            summary="Summary",
            strengths=["A"],
            improvements=["B"],
            feedback=["C"],
        )
        response = httpx.Response(
            200,
            request=httpx.Request("POST", "https://example.org"),
            json={"choices": [{"message": {"content": json.dumps(out)}}]},
        )
        with patch("server.ai.httpx.post", return_value=response):
            rid = self.c.post(
                "/api/finish", json=dict(**self.finish, cloud=True)
            ).json()["id"]
            self.assertEqual(
                self.c.get("/api/history/" + rid).json()["overallScore"], 80
            )

    def test_validation(self):
        self.assertEqual(
            self.c.post(
                "/api/resume", files={"file": ("invalid.pdf", b"bad")}
            ).status_code,
            422,
        )
        self.assertEqual(
            self.c.post("/api/start", json={**self.setup, "count": 11}).status_code, 422
        )
        self.assertEqual(
            self.c.post(
                "/api/finish", json={**self.finish, "answers": [" "]}
            ).status_code,
            422,
        )
        self.assertEqual(
            TestClient(self.main.app).post("/api/login", json=self.creds).status_code,
            403,
        )

    def test_profile_validation_and_isolation(self):
        fields = {"phone": "+91 98765 43210", "college": "Example Institute"}
        self.assertEqual(self.c.patch("/api/me", json=fields).status_code, 200)
        self.assertEqual(
            self.c.patch("/api/me", json={**fields, "phone": "oops"}).status_code, 422
        )
        self.assertEqual(
            self.c.patch(
                "/api/me", json={**fields, "email": "a@example.com"}
            ).status_code,
            422,
        )
        self.c.post("/api/logout", json={})
        self.assertEqual(self.c.patch("/api/me", json=fields).status_code, 401)
        self.c.post(
            "/api/signup",
            json=dict(
                name="Test two", email="second@example.com", password="secondpass"
            ),
        )
        self.assertIsNone(self.c.get("/api/me").json()["college"])
        self.c.post("/api/login", json=self.creds)
        self.assertEqual(self.c.get("/api/me").json()["phone"], fields["phone"])
        self.assertEqual(
            self.c.patch("/api/me", json={"phone": "", "college": ""}).json()[
                "college"
            ],
            "",
        )

    def test_skills_and_suggestions(self):
        d = Document()
        d.add_paragraph(
            "Projects built using React.js PostgreSQL and OOP with Git. Created a simple dashboard."
        )
        f = io.BytesIO()
        d.save(f)
        self.c.post("/api/resume", files={"file": ("sample.docx", f.getvalue())})
        req = dict(
            role="Frontend Developer",
            job="ReactJS, SQL and TypeScript. Object-oriented programming. Must know Java and Docker.",
        )
        data = self.c.post("/api/scan", json=req).json()["match"]
        self.assertEqual(set(data["matched_skills"]), {"React", "SQL", "OOP"})
        self.assertEqual(
            set(data["missing_keywords"]), {"Java", "TypeScript", "Docker"}
        )
        self.assertIn("Education", data["plan"]["absent"])
        data = self.c.post(
            "/api/scan", json={**req, "job": "Graduates welcome. Apply before Monday."}
        ).json()["match"]
        self.assertTrue(data["role_fallback"])
        self.assertEqual(data["plan"]["basis"], "role")
        self.assertIn("React", data["matched_skills"])
        self.assertIn("CSS", data["plan"]["missing"])
        self.assertTrue(data["plan"]["tips"])

    def test_snippets_and_review(self):
        req = {
            **self.finish,
            "cloud": True,
            "answers": [""],
            "snippets": [{"language": "SQL", "code": "SELECT 1;"}],
        }
        review = dict(
            technicalScore=90,
            communicationScore=80,
            summary="Review",
            strengths=["Simple"],
            improvements=["Test"],
            feedback=["Try a join"],
        )
        with patch(
            "server.ai.httpx.post",
            return_value=httpx.Response(
                200,
                request=httpx.Request("POST", "https://example.org"),
                json={"choices": [{"message": {"content": json.dumps(review)}}]},
            ),
        ) as post:
            rid = self.c.post("/api/finish", json=req).json()["id"]
            self.assertIn(
                "SELECT 1;", post.call_args.kwargs["json"]["messages"][1]["content"]
            )
        report = self.c.get("/api/history/" + rid).json()
        self.assertEqual(report["snippets"], req["snippets"])
        self.assertEqual(report["feedback"], review["feedback"])
        for bad in [
            req["snippets"] * 2,
            [dict(language="SQL", code=" " * 3)],
            [dict(language="SQL", code="a" * 6001)],
        ]:
            self.assertEqual(
                self.c.post("/api/finish", json={**req, "snippets": bad}).status_code,
                422,
            )
