import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from contextlib import contextmanager
import logging
from .db_models import Base, ContentRagContext

logger = logging.getLogger("DataPipeline.DBLoader")

class DBLoader:
    def __init__(self):
        # Load env for DB connection
        try:
            from dotenv import load_dotenv
            base_dir = os.path.dirname(os.path.abspath(__file__))
            # Path to service_b/.env
            env_path = os.path.join(base_dir, "..", "..", ".env")
            if os.path.exists(env_path):
                load_dotenv(env_path)
                print(f"📄 [DBLoader] Loaded .env from {env_path}")
            else:
                print(f"⚠️ [DBLoader] .env not found at {env_path}")
        except Exception as e:
            print(f"⚠️ [DBLoader] Error loading .env: {e}")

        self.db_url = os.getenv("DB_URL")
        
        # Fallback if DB_URL is not set
        if not self.db_url:
            user = os.getenv("DB_USER", "root")
            password = os.getenv("DB_PASSWORD", "withy1234") # Default password might be wrong
            host = os.getenv("DB_HOST", "i14A107.p.ssafy.io") # UPDATED DEFAULT HOST
            port = os.getenv("DB_PORT", "3306")
            db_name = os.getenv("DB_NAME", "withy")
            
            # Mask password for logging
            masked_pwd = "*" * len(password) if password else "NONE"
            print(f"🔌 [DBLoader] Connecting to: {user}: {masked_pwd} @ {host}:{port}/{db_name}")
            
            self.db_url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{db_name}"

        self.engine = create_engine(self.db_url, pool_recycle=3600)
        self.Session = sessionmaker(bind=self.engine)

        # Create table if not exists (Optional, usually handled by migration)
        # Base.metadata.create_all(self.engine)

    @contextmanager
    def session_scope(self):
        session = self.Session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"DB Errors: {e}")
            raise
        finally:
            session.close()

    def save_context(self, content_id: int, rag_text: str, source_type: str):
        """
        Saves or updates the RAG context for a specific content_id.
        """
        if not rag_text:
            logger.warning(f"⚠️ [DB Load] Skipping Content ID {content_id}: Empty text.")
            return
        
        logger.info(f"💾 [DB Load] Saving Context - Content ID: {content_id}, Length: {len(rag_text)}")

        with self.session_scope() as session:
            # Check if exists
            existing = session.query(ContentRagContext).filter_by(content_id=content_id).first()
            
            if existing:
                existing.rag_text = rag_text
                existing.source_type = source_type
                logger.info(f"✅ [DB Load] Updated context for Content ID {content_id}")
            else:
                new_entry = ContentRagContext(
                    content_id=content_id,
                    rag_text=rag_text,
                    source_type=source_type
                )
                session.add(new_entry)
                logger.info(f"✅ [DB Load] Inserted context for Content ID {content_id}")
