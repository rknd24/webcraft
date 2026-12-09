# APIの出力の型を切り出す

from pydantic import BaseModel, Field, EmailStr, field_validator

class CategoryOut(BaseModel):
    category_id: int
    category_name: str

class OptionOut(BaseModel):
    option_id: int
    option_text: str

class QuestionOut(BaseModel):
    que_id: int
    que_statement: str
    options: list[OptionOut]

class AnswerIn(BaseModel):
    option_id: int

class AnswerOut(BaseModel):
    is_correct: bool
    correct_option_id: int
    que_explanation: str

class RegisterIn(BaseModel):
    user_name: str = Field(min_length=1, max_length=50)
    mail_address: EmailStr = Field(max_length=254)
    password: str = Field(min_length=15, max_length=128)

    @field_validator("mail_address")
    @classmethod
    def lower_mail_address(cls, mail_address):
        return mail_address.lower()

class RegisterOut(BaseModel):
    user_id: int
    user_name: str
    mail_address: str

class LoginIn(BaseModel):
    mail_address: EmailStr = Field(max_length=254)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("mail_address")
    @classmethod
    def lower_mail_address(cls, mail_address):
        return mail_address.lower()

class LoginOut(BaseModel):
    user_id: int
    user_name: str
    mail_address: str
