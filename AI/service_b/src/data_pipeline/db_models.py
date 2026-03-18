from sqlalchemy import Column, BigInteger, String, Text, DateTime, Enum, func
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()

class ContentRagContext(Base):
    """
    AI가 정제한 영화/TV 쇼의 줄거리 및 컨텍스트 정보를 저장하는 테이블.
    Spring의 `contents` 테이블과 1:1 관계를 가짐.
    """
    __tablename__ = 'content_rag_contexts'

    # contents 테이블의 PK와 1:1 매핑
    content_id = Column(BigInteger, primary_key=True, comment="S14S11A107 contents table ID (FK)")
    
    # AI 정제 텍스트 (4000자 이상 가능하므로 LONGTEXT 대응 Text 타입 사용)
    rag_text = Column(Text, nullable=False, comment="AI Refined Plot & Context")
    
    # 데이터 출처 (GLOBAL=Wikipedia, LOCAL=Namuwiki 등)
    source_type = Column(String(50), nullable=True, comment="Source Types: WIKI_EN, NAMUWIKI")
    
    # 메타데이터
    created_at = Column(DateTime, default=func.now(), nullable=False)
    # updated_at 컬럼이 실제 DB 테이블에 존재하지 않음 (스키마 불일치 수정)
    # updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    def __repr__(self):
        return f"<ContentRagContext(content_id={self.content_id}, source={self.source_type})>"
