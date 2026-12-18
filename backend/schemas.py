from typing import Optional
from pydantic import BaseModel, Field

class LoginRequest(BaseModel):
    username: str
    password: str

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

class UserCreate(BaseModel):
    username: str
    password: str
    full_name: str
    role: str = "staff"
    is_locked: bool = False

class UserUpdate(BaseModel):
    full_name: str
    role: str
    password: Optional[str] = None
    is_locked: Optional[bool] = None

class UserLockRequest(BaseModel):
    is_locked: bool

class CategoryCreate(BaseModel):
    name: str

class BookCreate(BaseModel):
    title: str
    author: str = ""
    category: str
    total: int = Field(gt=0)
    cover_image: Optional[str] = None

class MemberCreate(BaseModel):
    name: str
    email: str
    phone: str = ""

class BorrowCreate(BaseModel):
    member_id: int
    book_id: int
    days: int = Field(default=14, gt=0)

class BorrowRenew(BaseModel):
    days: int = Field(default=7, gt=0, le=30)

class EmailReminderRequest(BaseModel):
    borrow_id: Optional[int] = None
    recipient: str
    name: str
    book_title: str
    due_date: str
    fine: Optional[int] = None

class FineActionRequest(BaseModel):
    note: Optional[str] = None
