"""
Test PostgreSQL connection with different passwords
"""
import asyncpg
import asyncio

async def test_password(password):
    """Test if password works"""
    try:
        conn = await asyncpg.connect(
            host='localhost',
            port=5432,
            user='legalrag_user',
            password=password,
            database='legalrag',
            timeout=5
        )
        version = await conn.fetchval('SELECT version()')
        await conn.close()
        return True, version[:50]
    except asyncpg.exceptions.InvalidPasswordError:
        return False, "Invalid password"
    except Exception as e:
        return False, str(e)

async def main():
    passwords = [
        "henry",
        "change_me_in_production",
        "legalrag_password",  # From .env.example
        "legalrag",
        ""
    ]
    
    print("Testing PostgreSQL passwords...")
    print("=" * 60)
    
    for pwd in passwords:
        pwd_display = pwd if pwd else "(empty)"
        success, message = await test_password(pwd)
        
        if success:
            print(f"✓ SUCCESS: '{pwd_display}'")
            print(f"  PostgreSQL version: {message}")
            print(f"\n** USE THIS PASSWORD IN .env **")
            return pwd
        else:
            print(f"✗ FAILED: '{pwd_display}' - {message}")
    
    print("\n❌ None of the common passwords worked.")
    print("\nYou may need to:")
    print("1. Check your PostgreSQL logs")
    print("2. Reset the password for legalrag_user")
    print("3. Create the user if it doesn't exist")

if __name__ == "__main__":
    result = asyncio.run(main())
