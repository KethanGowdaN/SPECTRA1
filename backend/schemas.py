from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
class LoginIn(BaseModel): email:str; password:str
class UserOut(BaseModel): id:int; email:str; name:str; role:str
class QuestionIn(BaseModel):
    qid:str; topic:str; setter:str; difficulty:int=Field(ge=1,le=5); question_text:str
    option_a:str; option_b:str; option_c:str; option_d:str; answer:str=Field(pattern="^[ABCD]$")
class GenerateIn(BaseModel): centre_code:str; release_at:datetime
class ApproveIn(BaseModel): approved:bool=True
class LeakIn(BaseModel): text:str
