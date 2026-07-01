from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List
import time
from collections import defaultdict

app = FastAPI(title="GPA Calculator API", version="1.0")

# === Middleware ===

# 1️⃣ CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 2️⃣ Compression
app.add_middleware(GZipMiddleware, minimum_size=1000)

# 3️⃣ Logging + Validation
@app.middleware("http")
async def gpa_middleware(request: Request, call_next):
    start_time = time.time()
    
    # تسجيل الطلب
    print(f"📥 {request.method} {request.url.path} - من {request.client.host}")
    
    # التحقق من صحة البيانات لطلبات POST
    if request.method == "POST" and request.url.path in ["/calculate-year", "/calculate-cumulative"]:
        try:
            body = await request.json()
            
            # التحقق من GPA
            if "terms" in body:
                for term in body["terms"]:
                    if term.get("gpa", 0) < 0 or term.get("gpa", 0) > 4:
                        return JSONResponse(
                            status_code=400,
                            content={"error": "❌ GPA يجب أن يكون بين 0 و 4"}
                        )
                    if term.get("hours", 0) <= 0:
                        return JSONResponse(
                            status_code=400,
                            content={"error": "❌ عدد الساعات يجب أن يكون أكبر من 0"}
                        )
            
            # إعادة تعيين الجسم
            #request._body = body
        except:
            pass
    
    # معالجة الطلب
    response = await call_next(request)
    
    # إضافة وقت المعالجة
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.3f}s"
    
    # تسجيل الأخطاء
    if response.status_code >= 400:
        print(f"⚠️ خطأ {response.status_code} في {request.url.path}")
    
    print(f"📤 {response.status_code} - الوقت: {process_time:.3f}s")
    
    return response

# === Models ===
class Term(BaseModel):
    term_number: int
    gpa: float
    hours: int

class AcademicYear(BaseModel):
    year_number: int
    terms: List[Term]

# === Functions ===
def calculate_year_gpa(terms: List[Term]):
    total_hours = sum(term.hours for term in terms)
    if total_hours == 0:
        return 0
    total_grade_points = sum(term.gpa * term.hours for term in terms)
    return total_grade_points / total_hours

# === Endpoints ===
"""@app.get("/")
def home():
    return {
        "name": "GPA Calculator API",
        "version": "1.0",
        "description": "API لحساب المعدل التراكمي للجامعة",
        "endpoints": {
            "/": "GET - معلومات عامة",
            "/calculate-year": "POST - حساب GPA لسنة واحدة",
            "/calculate-cumulative": "POST - حساب GPA التراكمي",
            "/docs": "GET - توثيق الـ API (Swagger)"
        }
    }"""
@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.post("/calculate-year")
def calculate_year(year_data: AcademicYear):
    try:
        gpa = calculate_year_gpa(year_data.terms)
        total_hours = sum(term.hours for term in year_data.terms)
        
        return {
            "year": year_data.year_number,
            "gpa": round(gpa, 2),
            "total_hours": total_hours,
            "number_of_terms": len(year_data.terms)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/calculate-cumulative")
def calculate_cumulative(years: List[AcademicYear]):
    try:
        total_hours = 0
        total_grade_points = 0
        results = []
        
        for year in years:
            year_gpa = calculate_year_gpa(year.terms)
            year_hours = sum(term.hours for term in year.terms)
            year_grade_points = year_gpa * year_hours
            
            total_hours += year_hours
            total_grade_points += year_grade_points
            
            results.append({
                "year": year.year_number,
                "gpa": round(year_gpa, 2),
                "hours": year_hours
            })
        
        cumulative_gpa = total_grade_points / total_hours if total_hours > 0 else 0
        
        return {
            "years": results,
            "cumulative_gpa": round(cumulative_gpa, 2),
            "total_hours": total_hours
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
app.mount("/static", StaticFiles(directory="static"), name="static")
@app.get("/ui")
async def serve_ui():
    return FileResponse("static/index.html")    