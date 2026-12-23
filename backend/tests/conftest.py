import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = "sqlite:///" + os.path.join(_tmp, "test.db").replace("\\", "/")
os.environ["APP_ENV"] = "development"
os.environ["FRONTEND_DIR"] = os.path.join(_tmp, "no-frontend")
os.environ["LLM_API_KEY"] = ""  # empty means rules-only; also stops a local .env from enabling AI in tests
os.environ["JWT_SECRET"] = "test-only-secret-with-more-than-thirty-two-bytes"
