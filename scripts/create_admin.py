"""
Script to create an admin user.
Usage: python -m scripts.create_admin <email> <password>
"""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db import get_session
from app.core.auth import hash_password
from app.domain.models import User
from sqlmodel import select

def create_admin(email: str, password: str):
    """Create an admin user."""
    session = next(get_session())
    
    # Check if user already exists
    existing_user = session.exec(select(User).where(User.email == email)).first()
    
    if existing_user:
        # Make existing user admin
        existing_user.is_admin = True
        existing_user.hashed_password = hash_password(password)
        session.add(existing_user)
        session.commit()
        print(f"✅ User {email} is now an admin")
    else:
        # Create new admin user
        admin_user = User(
            email=email,
            hashed_password=hash_password(password),
            is_admin=True,
            is_verified=True
        )
        session.add(admin_user)
        session.commit()
        print(f"✅ Admin user {email} created successfully")
    
    session.close()

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python -m scripts.create_admin <email> <password>")
        sys.exit(1)
    
    email = sys.argv[1]
    password = sys.argv[2]
    
    if len(password) < 8:
        print("❌ Password must be at least 8 characters long")
        sys.exit(1)
    
    create_admin(email, password)
