import asyncio
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.models import user, project, segment, glossary, audit  # noqa: F401
from app.models.segment import Segment, SegmentStatus
from app.models.project import Project
from app.services.llm_service import translate_segment

engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

project = db.query(Project).first()
segment = db.query(Segment).first()

if segment:
    print(f"Translating: {segment.source_text}")
    try:
        res = asyncio.run(translate_segment(segment, project, db))
        print("RESULT:")
        print(res)
    except Exception as e:
        print("ERROR:")
        print(repr(e))
else:
    print("No segment found")
