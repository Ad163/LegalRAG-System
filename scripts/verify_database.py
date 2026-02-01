"""
Test database connection and verify schema.
Run this to confirm the database is set up correctly.
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.database import init_db, close_db, get_db_session, check_pgvector_extension
from src.utils.config import settings, setup_logging
from sqlalchemy import text


async def test_database():
    """Test database connection and schema."""
    
    # Setup logging
    setup_logging()
    
    print("=" * 60)
    print("LegalRAG Database Setup Verification")
    print("=" * 60)
    print()
    
    # Initialize database
    print(f"📊 Connecting to database: {settings.postgres_db}")
    await init_db(settings.database_url, echo=False)
    print("✅ Database connection established")
    print()
    
    # Check pgvector extension
    print("🔍 Checking pgvector extension...")
    pgvector_ok = await check_pgvector_extension()
    if pgvector_ok:
        print("✅ pgvector extension is enabled")
    else:
        print("❌ pgvector extension is NOT enabled")
    print()
    
    # List all tables
    print("📋 Checking database tables...")
    async with get_db_session() as session:
        result = await session.execute(text("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """))
        tables = [row[0] for row in result]
        
        if tables:
            print(f"✅ Found {len(tables)} tables:")
            for table in tables:
                print(f"   - {table}")
        else:
            print("❌ No tables found")
    print()
    
    # Check indexes
    print("🔗 Checking indexes...")
    async with get_db_session() as session:
        result = await session.execute(text("""
            SELECT 
                tablename,
                indexname,
                indexdef
            FROM pg_indexes
            WHERE schemaname = 'public'
            AND tablename IN ('document_chunks', 'query_traces', 'documents')
            ORDER BY tablename, indexname
        """))
        indexes = list(result)
        
        if indexes:
            print(f"✅ Found {len(indexes)} indexes")
            
            # Group by table
            from collections import defaultdict
            by_table = defaultdict(list)
            for tablename, indexname, indexdef in indexes:
                by_table[tablename].append(indexname)
            
            for table, idx_list in sorted(by_table.items()):
                print(f"\n   {table}: {len(idx_list)} indexes")
                for idx in idx_list:
                    print(f"      - {idx}")
        else:
            print("❌ No indexes found")
    print()
    
    # Check vector embedding column
    print("🎯 Verifying pgvector integration...")
    async with get_db_session() as session:
        result = await session.execute(text("""
            SELECT 
                column_name,
                data_type,
                udt_name
            FROM information_schema.columns
            WHERE table_name = 'document_chunks'
            AND column_name = 'embedding'
        """))
        row = result.fetchone()
        
        if row:
            print(f"✅ Embedding column found:")
            print(f"   - Column: {row[0]}")
            print(f"   - Type: {row[1]} ({row[2]})")
        else:
            print("❌ Embedding column not found")
    print()
    
    print("=" * 60)
    print("✅ Database setup verification complete!")
    print("=" * 60)
    print()
    print("Next steps:")
    print("1. Start building the ingestion pipeline")
    print("2. Implement the chunking engine")
    print("3. Set up hybrid retrieval")
    print()
    
    # Close database connection
    await close_db()


if __name__ == "__main__":
    asyncio.run(test_database())
