from pydantic import BaseModel,EmailStr,model_validator,ConfigDict  
from enum import Enum
from typing import Optional

class District(str,Enum):
    Ariyalur = "Ariyalur"
    Chengalpattu = "Chengalpattu"
    Chennai = "Chennai"
    Coimbatore = "Coimbatore"
    Cuddalore = "Cuddalore"
    Dharmapuri = "Dharmapuri"
    Dindigul = "Dindigul"
    Erode = "Erode"
    Kallakurichi = "Kallakurichi"
    Kanchipuram = "Kanchipuram"
    Kanyakumari = "Kanyakumari"
    Karur = "Karur"
    Krishnagiri = "Krishnagiri"
    Madurai = "Madurai"
    Mayiladuthurai = "Mayiladuthurai"
    Nagapattinam = "Nagapattinam"
    Namakkal = "Namakkal"
    Nilgiris = "Nilgiris"
    Perambalur = "Perambalur"
    Pudukkottai = "Pudukkottai"
    Ramanathapuram = "Ramanathapuram"
    Ranipet = "Ranipet"
    Salem = "Salem"
    Sivaganga = "Sivaganga"
    Tenkasi = "Tenkasi"
    Thanjavur = "Thanjavur"
    Theni = "Theni"
    Thoothukudi = "Thoothukudi"
    Tiruchirappalli = "Tiruchirappalli"
    Tirunelveli = "Tirunelveli"
    Tirupathur = "Tirupathur"
    Tiruppur = "Tiruppur"
    Tiruvallur = "Tiruvallur"
    Tiruvannamalai = "Tiruvannamalai"
    Tiruvarur = "Tiruvarur"
    Vellore = "Vellore"
    Viluppuram = "Viluppuram"
    Virudhunagar = "Virudhunagar"

class UserSignUp(BaseModel):
    name:str
    region:District
    email:EmailStr
    phone:str
    password:str
    c_password:Optional[str] = None
    aadhar:str
    costPreferences:str
    image:Optional[str] = "/download.jpg"

    @model_validator(mode="after")
    def check_passwords_match(self):
        if self.c_password is not None and self.password != self.c_password:
            raise ValueError("Passwords do not match")
        return self

class UserLogin(BaseModel):
    email:EmailStr
    password:str

class UserResponse(BaseModel):
    id:int
    name:str
    region:str
    email:str
    phone:str
    costPreferences:str
    image:Optional[str] = "/download.jpg"
    is_active:bool=True

    model_config = ConfigDict(from_attributes=True)
