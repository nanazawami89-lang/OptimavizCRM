from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File, Form, Depends
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import io
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr, ConfigDict
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone, timedelta
import asyncio
import resend
import pandas as pd

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Resend configuration
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')
if RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')

# Twilio configuration
TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', '')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')
TWILIO_PHONE_NUMBER = os.environ.get('TWILIO_PHONE_NUMBER', '')
TWILIO_WHATSAPP_NUMBER = os.environ.get('TWILIO_WHATSAPP_NUMBER', '')

# Create the main app
app = FastAPI()
api_router = APIRouter(prefix="/api")

# Import auth module
from auth import create_auth_router, seed_admin, get_current_user, require_admin

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# ==================== MODELS ====================

class BrandFunnel(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    brand_id: str
    brand_name: str
    stages: List[str]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Lead(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    brand_id: str
    brand_name: str
    funnel_stage: str
    name: str
    email: EmailStr
    phone: str
    notes: Optional[str] = ""
    tags: List[str] = []
    custom_fields: Dict[str, Any] = {}
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EmailTemplate(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    brand_id: str
    brand_name: str
    template_name: str
    subject: str
    html_content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EmailHistory(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    lead_id: str
    brand_id: str
    recipient_email: EmailStr
    subject: str
    html_content: str
    status: str
    email_id: Optional[str] = None
    error_message: Optional[str] = None
    sequence_id: Optional[str] = None
    sequence_step: Optional[int] = None
    sent_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CallLog(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    lead_id: str
    brand_id: str
    phone_number: str
    duration: int = 0
    status: str
    notes: Optional[str] = ""
    call_sid: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WhatsAppMessage(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    lead_id: str
    brand_id: str
    phone_number: str
    message: str
    direction: str
    status: str
    message_sid: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Lead Note Model
class LeadNote(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    lead_id: str
    content: str
    author: Optional[str] = ""
    author_id: Optional[str] = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Brand Custom Field
class BrandCustomField(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    brand_id: str
    field_name: str
    field_type: str = "text"  # text, number, date, select
    options: List[str] = []  # for select type
    required: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Email Sequence Models
class EmailSequenceStep(BaseModel):
    step_number: int
    name: str  # e.g., "Welcome Email"
    subject: str
    html_content: str
    delay_days: int = 0  # Days after previous step (0 = immediate)

class EmailSequence(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    brand_id: str
    brand_name: str
    name: str
    description: Optional[str] = ""
    trigger_stage: Optional[str] = None  # Auto-enroll when lead enters this stage
    active: bool = True
    steps: List[EmailSequenceStep] = []
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class LeadEnrollment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    lead_id: str
    sequence_id: str
    brand_id: str
    current_step: int = 0  # 0 = not started, 1 = step 1 sent, etc.
    next_send_at: Optional[datetime] = None
    status: str = "active"  # active, completed, paused, cancelled
    enrolled_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

# ==================== REQUEST MODELS ====================

class BrandFunnelCreate(BaseModel):
    brand_id: str
    brand_name: str
    stages: List[str]

class LeadCreate(BaseModel):
    brand_id: str
    brand_name: str
    funnel_stage: str
    name: str
    email: EmailStr
    phone: str
    notes: Optional[str] = ""
    tags: List[str] = []
    custom_fields: Dict[str, Any] = {}

class LeadUpdate(BaseModel):
    funnel_stage: Optional[str] = None
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None
    custom_fields: Optional[Dict[str, Any]] = None

class EmailRequest(BaseModel):
    lead_id: str
    subject: str
    html_content: str

class EmailTemplateCreate(BaseModel):
    brand_id: str
    brand_name: str
    template_name: str
    subject: str
    html_content: str

class CallRequest(BaseModel):
    lead_id: str
    notes: Optional[str] = ""

class WhatsAppMessageRequest(BaseModel):
    lead_id: str
    message: str

class EmailSequenceCreate(BaseModel):
    brand_id: str
    brand_name: str
    name: str
    description: Optional[str] = ""
    trigger_stage: Optional[str] = None
    active: bool = True
    steps: List[EmailSequenceStep] = []

class EnrollLeadRequest(BaseModel):
    lead_id: str
    sequence_id: str

class BulkEnrollRequest(BaseModel):
    lead_ids: List[str]
    sequence_id: str

class LeadNoteCreate(BaseModel):
    lead_id: str
    content: str

class BrandCustomFieldCreate(BaseModel):
    brand_id: str
    field_name: str
    field_type: str = "text"
    options: List[str] = []
    required: bool = False

# ==================== HELPER FUNCTIONS ====================

async def get_lead_by_id(lead_id: str) -> Lead:
    doc = await db.leads.find_one({"id": lead_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Lead not found")
    if isinstance(doc['created_at'], str):
        doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    if isinstance(doc['updated_at'], str):
        doc['updated_at'] = datetime.fromisoformat(doc['updated_at'])
    return Lead(**doc)

async def send_email_via_resend(to_email: str, subject: str, html_content: str) -> dict:
    """Send email via Resend, returns dict with status info"""
    if not RESEND_API_KEY:
        return {"status": "pending", "error": "Resend API key not configured"}
    
    params = {
        "from": SENDER_EMAIL,
        "to": [to_email],
        "subject": subject,
        "html": html_content
    }
    
    try:
        email = await asyncio.to_thread(resend.Emails.send, params)
        return {"status": "sent", "email_id": email.get("id")}
    except Exception as e:
        return {"status": "failed", "error": str(e)}

# ==================== BRAND FUNNEL ENDPOINTS ====================

@api_router.post("/brand-funnels", response_model=BrandFunnel)
async def create_brand_funnel(funnel: BrandFunnelCreate):
    funnel_obj = BrandFunnel(**funnel.model_dump())
    doc = funnel_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.brand_funnels.insert_one(doc)
    return funnel_obj

@api_router.get("/brand-funnels/{brand_id}", response_model=BrandFunnel)
async def get_brand_funnel(brand_id: str):
    doc = await db.brand_funnels.find_one({"brand_id": brand_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Brand funnel not found")
    if isinstance(doc['created_at'], str):
        doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return BrandFunnel(**doc)

@api_router.get("/brand-funnels", response_model=List[BrandFunnel])
async def get_all_brand_funnels():
    docs = await db.brand_funnels.find({}, {"_id": 0}).to_list(100)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [BrandFunnel(**doc) for doc in docs]

@api_router.put("/brand-funnels/{brand_id}")
async def update_brand_funnel(brand_id: str, stages: List[str]):
    result = await db.brand_funnels.update_one(
        {"brand_id": brand_id},
        {"$set": {"stages": stages}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Brand funnel not found")
    return {"status": "success", "message": "Funnel stages updated"}

# ==================== LEAD ENDPOINTS ====================

@api_router.post("/leads", response_model=Lead)
async def create_lead(lead: LeadCreate):
    lead_obj = Lead(**lead.model_dump())
    doc = lead_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    doc['updated_at'] = doc['updated_at'].isoformat()
    await db.leads.insert_one(doc)
    
    # Auto-enroll in sequences triggered by this stage
    await auto_enroll_in_sequences(lead_obj)
    
    return lead_obj

@api_router.get("/leads", response_model=List[Lead])
async def get_all_leads(brand_id: Optional[str] = None, funnel_stage: Optional[str] = None):
    query = {}
    if brand_id:
        query['brand_id'] = brand_id
    if funnel_stage:
        query['funnel_stage'] = funnel_stage
    
    docs = await db.leads.find(query, {"_id": 0}).to_list(1000)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
        if isinstance(doc['updated_at'], str):
            doc['updated_at'] = datetime.fromisoformat(doc['updated_at'])
    return [Lead(**doc) for doc in docs]

@api_router.get("/leads/{lead_id}", response_model=Lead)
async def get_lead(lead_id: str):
    return await get_lead_by_id(lead_id)

@api_router.put("/leads/{lead_id}", response_model=Lead)
async def update_lead(lead_id: str, update: LeadUpdate):
    update_data = {k: v for k, v in update.model_dump().items() if v is not None}
    update_data['updated_at'] = datetime.now(timezone.utc).isoformat()
    
    # Get original lead to check if stage changed
    original = await get_lead_by_id(lead_id)
    old_stage = original.funnel_stage
    
    result = await db.leads.update_one(
        {"id": lead_id},
        {"$set": update_data}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    
    updated_lead = await get_lead_by_id(lead_id)
    
    # Auto-enroll if stage changed
    if 'funnel_stage' in update_data and update_data['funnel_stage'] != old_stage:
        await auto_enroll_in_sequences(updated_lead)
    
    return updated_lead

@api_router.delete("/leads/{lead_id}")
async def delete_lead(lead_id: str):
    result = await db.leads.delete_one({"id": lead_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Lead not found")
    # Cancel all enrollments
    await db.lead_enrollments.update_many(
        {"lead_id": lead_id, "status": "active"},
        {"$set": {"status": "cancelled"}}
    )
    return {"status": "success", "message": "Lead deleted"}

# ==================== EMAIL ENDPOINTS ====================

@api_router.post("/emails/send")
async def send_email_endpoint(request: EmailRequest):
    lead = await get_lead_by_id(request.lead_id)
    result = await send_email_via_resend(lead.email, request.subject, request.html_content)
    
    email_history = EmailHistory(
        lead_id=request.lead_id,
        brand_id=lead.brand_id,
        recipient_email=lead.email,
        subject=request.subject,
        html_content=request.html_content,
        status=result["status"],
        email_id=result.get("email_id"),
        error_message=result.get("error")
    )
    doc = email_history.model_dump()
    doc['sent_at'] = doc['sent_at'].isoformat()
    await db.email_history.insert_one(doc)
    
    if result["status"] == "failed":
        raise HTTPException(status_code=500, detail=f"Failed to send email: {result['error']}")
    
    return {
        "status": result["status"],
        "message": f"Email {result['status']} for {lead.email}",
        "email_id": result.get("email_id") or email_history.id
    }

@api_router.get("/emails/history/{lead_id}", response_model=List[EmailHistory])
async def get_email_history(lead_id: str):
    docs = await db.email_history.find({"lead_id": lead_id}, {"_id": 0}).sort("sent_at", -1).to_list(100)
    for doc in docs:
        if isinstance(doc['sent_at'], str):
            doc['sent_at'] = datetime.fromisoformat(doc['sent_at'])
    return [EmailHistory(**doc) for doc in docs]

@api_router.get("/emails/history", response_model=List[EmailHistory])
async def get_all_email_history(brand_id: Optional[str] = None):
    query = {}
    if brand_id:
        query['brand_id'] = brand_id
    docs = await db.email_history.find(query, {"_id": 0}).sort("sent_at", -1).to_list(1000)
    for doc in docs:
        if isinstance(doc['sent_at'], str):
            doc['sent_at'] = datetime.fromisoformat(doc['sent_at'])
    return [EmailHistory(**doc) for doc in docs]

# ==================== EMAIL TEMPLATE ENDPOINTS ====================

@api_router.post("/email-templates", response_model=EmailTemplate)
async def create_email_template(template: EmailTemplateCreate):
    template_obj = EmailTemplate(**template.model_dump())
    doc = template_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.email_templates.insert_one(doc)
    return template_obj

@api_router.get("/email-templates", response_model=List[EmailTemplate])
async def get_email_templates(brand_id: Optional[str] = None):
    query = {}
    if brand_id:
        query['brand_id'] = brand_id
    docs = await db.email_templates.find(query, {"_id": 0}).to_list(100)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [EmailTemplate(**doc) for doc in docs]

@api_router.delete("/email-templates/{template_id}")
async def delete_email_template(template_id: str):
    result = await db.email_templates.delete_one({"id": template_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Template not found")
    return {"status": "success", "message": "Template deleted"}

# ==================== EMAIL SEQUENCES ENDPOINTS ====================

@api_router.post("/sequences", response_model=EmailSequence)
async def create_sequence(sequence: EmailSequenceCreate):
    seq_obj = EmailSequence(**sequence.model_dump())
    doc = seq_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.email_sequences.insert_one(doc)
    return seq_obj

@api_router.get("/sequences", response_model=List[EmailSequence])
async def get_sequences(brand_id: Optional[str] = None):
    query = {}
    if brand_id:
        query['brand_id'] = brand_id
    docs = await db.email_sequences.find(query, {"_id": 0}).to_list(100)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [EmailSequence(**doc) for doc in docs]

@api_router.get("/sequences/{sequence_id}", response_model=EmailSequence)
async def get_sequence(sequence_id: str):
    doc = await db.email_sequences.find_one({"id": sequence_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Sequence not found")
    if isinstance(doc['created_at'], str):
        doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return EmailSequence(**doc)

@api_router.put("/sequences/{sequence_id}", response_model=EmailSequence)
async def update_sequence(sequence_id: str, sequence: EmailSequenceCreate):
    update_data = sequence.model_dump()
    result = await db.email_sequences.update_one(
        {"id": sequence_id},
        {"$set": update_data}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Sequence not found")
    return await get_sequence(sequence_id)

@api_router.delete("/sequences/{sequence_id}")
async def delete_sequence(sequence_id: str):
    result = await db.email_sequences.delete_one({"id": sequence_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Sequence not found")
    # Cancel all enrollments
    await db.lead_enrollments.update_many(
        {"sequence_id": sequence_id, "status": "active"},
        {"$set": {"status": "cancelled"}}
    )
    return {"status": "success", "message": "Sequence deleted"}

# ==================== ENROLLMENT ENDPOINTS ====================

@api_router.post("/enrollments/enroll", response_model=LeadEnrollment)
async def enroll_lead(request: EnrollLeadRequest):
    lead = await get_lead_by_id(request.lead_id)
    sequence = await get_sequence(request.sequence_id)
    
    # Check if already enrolled
    existing = await db.lead_enrollments.find_one({
        "lead_id": request.lead_id,
        "sequence_id": request.sequence_id,
        "status": "active"
    })
    if existing:
        raise HTTPException(status_code=400, detail="Lead already enrolled in this sequence")
    
    enrollment = LeadEnrollment(
        lead_id=request.lead_id,
        sequence_id=request.sequence_id,
        brand_id=lead.brand_id,
        current_step=0,
        next_send_at=datetime.now(timezone.utc),  # Send first step immediately
        status="active"
    )
    
    doc = enrollment.model_dump()
    doc['enrolled_at'] = doc['enrolled_at'].isoformat()
    if doc['next_send_at']:
        doc['next_send_at'] = doc['next_send_at'].isoformat()
    await db.lead_enrollments.insert_one(doc)
    
    return enrollment

@api_router.post("/enrollments/bulk-enroll")
async def bulk_enroll_leads(request: BulkEnrollRequest):
    sequence = await get_sequence(request.sequence_id)
    
    enrolled = []
    skipped = []
    
    for lead_id in request.lead_ids:
        try:
            lead = await get_lead_by_id(lead_id)
            
            # Check if already enrolled
            existing = await db.lead_enrollments.find_one({
                "lead_id": lead_id,
                "sequence_id": request.sequence_id,
                "status": "active"
            })
            if existing:
                skipped.append(lead_id)
                continue
            
            enrollment = LeadEnrollment(
                lead_id=lead_id,
                sequence_id=request.sequence_id,
                brand_id=lead.brand_id,
                current_step=0,
                next_send_at=datetime.now(timezone.utc),
                status="active"
            )
            
            doc = enrollment.model_dump()
            doc['enrolled_at'] = doc['enrolled_at'].isoformat()
            if doc['next_send_at']:
                doc['next_send_at'] = doc['next_send_at'].isoformat()
            await db.lead_enrollments.insert_one(doc)
            enrolled.append(lead_id)
        except Exception as e:
            skipped.append(lead_id)
    
    return {
        "status": "success",
        "enrolled_count": len(enrolled),
        "skipped_count": len(skipped),
        "enrolled": enrolled,
        "skipped": skipped
    }

@api_router.get("/enrollments/lead/{lead_id}")
async def get_lead_enrollments(lead_id: str):
    docs = await db.lead_enrollments.find({"lead_id": lead_id}, {"_id": 0}).to_list(100)
    enrollments = []
    for doc in docs:
        if isinstance(doc.get('enrolled_at'), str):
            doc['enrolled_at'] = datetime.fromisoformat(doc['enrolled_at'])
        if isinstance(doc.get('next_send_at'), str):
            doc['next_send_at'] = datetime.fromisoformat(doc['next_send_at'])
        if isinstance(doc.get('completed_at'), str):
            doc['completed_at'] = datetime.fromisoformat(doc['completed_at'])
        
        # Get sequence info
        seq = await db.email_sequences.find_one({"id": doc['sequence_id']}, {"_id": 0, "name": 1, "steps": 1})
        if seq:
            doc['sequence_name'] = seq.get('name', '')
            doc['total_steps'] = len(seq.get('steps', []))
        enrollments.append(doc)
    return enrollments

@api_router.get("/enrollments/sequence/{sequence_id}")
async def get_sequence_enrollments(sequence_id: str):
    docs = await db.lead_enrollments.find({"sequence_id": sequence_id}, {"_id": 0}).to_list(1000)
    for doc in docs:
        if isinstance(doc.get('enrolled_at'), str):
            doc['enrolled_at'] = datetime.fromisoformat(doc['enrolled_at'])
        if isinstance(doc.get('next_send_at'), str):
            doc['next_send_at'] = datetime.fromisoformat(doc['next_send_at'])
        if isinstance(doc.get('completed_at'), str):
            doc['completed_at'] = datetime.fromisoformat(doc['completed_at'])
    return docs

@api_router.put("/enrollments/{enrollment_id}/pause")
async def pause_enrollment(enrollment_id: str):
    result = await db.lead_enrollments.update_one(
        {"id": enrollment_id},
        {"$set": {"status": "paused"}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    return {"status": "success", "message": "Enrollment paused"}

@api_router.put("/enrollments/{enrollment_id}/resume")
async def resume_enrollment(enrollment_id: str):
    result = await db.lead_enrollments.update_one(
        {"id": enrollment_id},
        {"$set": {"status": "active"}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    return {"status": "success", "message": "Enrollment resumed"}

@api_router.delete("/enrollments/{enrollment_id}")
async def cancel_enrollment(enrollment_id: str):
    result = await db.lead_enrollments.update_one(
        {"id": enrollment_id},
        {"$set": {"status": "cancelled"}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    return {"status": "success", "message": "Enrollment cancelled"}

# ==================== AUTO ENROLLMENT ====================

async def auto_enroll_in_sequences(lead: Lead):
    """Auto-enroll a lead in sequences triggered by their current stage"""
    sequences = await db.email_sequences.find({
        "brand_id": lead.brand_id,
        "trigger_stage": lead.funnel_stage,
        "active": True
    }, {"_id": 0}).to_list(100)
    
    for seq in sequences:
        # Check not already enrolled
        existing = await db.lead_enrollments.find_one({
            "lead_id": lead.id,
            "sequence_id": seq['id'],
            "status": "active"
        })
        if existing:
            continue
        
        enrollment = LeadEnrollment(
            lead_id=lead.id,
            sequence_id=seq['id'],
            brand_id=lead.brand_id,
            current_step=0,
            next_send_at=datetime.now(timezone.utc),
            status="active"
        )
        doc = enrollment.model_dump()
        doc['enrolled_at'] = doc['enrolled_at'].isoformat()
        doc['next_send_at'] = doc['next_send_at'].isoformat()
        await db.lead_enrollments.insert_one(doc)
        logger.info(f"Auto-enrolled lead {lead.id} in sequence {seq['id']}")

# ==================== SEQUENCE SCHEDULER ====================

async def process_due_sequences():
    """Background task that processes due email sequence steps"""
    now = datetime.now(timezone.utc).isoformat()
    
    # Find active enrollments where next_send_at is due
    due_enrollments = await db.lead_enrollments.find({
        "status": "active",
        "next_send_at": {"$lte": now}
    }, {"_id": 0}).to_list(100)
    
    for enrollment in due_enrollments:
        try:
            # Get sequence
            seq_doc = await db.email_sequences.find_one({"id": enrollment['sequence_id']}, {"_id": 0})
            if not seq_doc:
                await db.lead_enrollments.update_one(
                    {"id": enrollment['id']},
                    {"$set": {"status": "cancelled"}}
                )
                continue
            
            steps = seq_doc.get('steps', [])
            if not steps:
                continue
            
            next_step_index = enrollment['current_step']  # 0-based
            
            if next_step_index >= len(steps):
                # Already completed
                await db.lead_enrollments.update_one(
                    {"id": enrollment['id']},
                    {"$set": {
                        "status": "completed",
                        "completed_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                continue
            
            # Get the step to send
            step = steps[next_step_index]
            
            # Get lead
            lead_doc = await db.leads.find_one({"id": enrollment['lead_id']}, {"_id": 0})
            if not lead_doc:
                await db.lead_enrollments.update_one(
                    {"id": enrollment['id']},
                    {"$set": {"status": "cancelled"}}
                )
                continue
            
            # Personalize content
            personalized_subject = step['subject'].replace("{{name}}", lead_doc.get('name', '')).replace("{{brand}}", lead_doc.get('brand_name', ''))
            personalized_content = step['html_content'].replace("{{name}}", lead_doc.get('name', '')).replace("{{brand}}", lead_doc.get('brand_name', ''))
            
            # Send email
            result = await send_email_via_resend(lead_doc['email'], personalized_subject, personalized_content)
            
            # Log to email history
            email_history = EmailHistory(
                lead_id=enrollment['lead_id'],
                brand_id=enrollment['brand_id'],
                recipient_email=lead_doc['email'],
                subject=personalized_subject,
                html_content=personalized_content,
                status=result["status"],
                email_id=result.get("email_id"),
                error_message=result.get("error"),
                sequence_id=enrollment['sequence_id'],
                sequence_step=next_step_index + 1
            )
            history_doc = email_history.model_dump()
            history_doc['sent_at'] = history_doc['sent_at'].isoformat()
            await db.email_history.insert_one(history_doc)
            
            # Update enrollment
            new_step = next_step_index + 1
            
            if new_step >= len(steps):
                # Sequence complete
                await db.lead_enrollments.update_one(
                    {"id": enrollment['id']},
                    {"$set": {
                        "current_step": new_step,
                        "status": "completed",
                        "completed_at": datetime.now(timezone.utc).isoformat(),
                        "next_send_at": None
                    }}
                )
            else:
                # Schedule next step
                next_step_data = steps[new_step]
                delay_days = next_step_data.get('delay_days', 1)
                next_send = datetime.now(timezone.utc) + timedelta(days=delay_days)
                
                await db.lead_enrollments.update_one(
                    {"id": enrollment['id']},
                    {"$set": {
                        "current_step": new_step,
                        "next_send_at": next_send.isoformat()
                    }}
                )
            
            logger.info(f"Sequence step {next_step_index + 1} processed for lead {enrollment['lead_id']}: {result['status']}")
        
        except Exception as e:
            logger.error(f"Error processing enrollment {enrollment.get('id')}: {str(e)}")

async def sequence_scheduler_loop():
    """Background loop that runs every 60 seconds to process sequences"""
    while True:
        try:
            await process_due_sequences()
        except Exception as e:
            logger.error(f"Scheduler error: {str(e)}")
        await asyncio.sleep(60)  # Check every minute

# Endpoint to manually trigger scheduler (for testing)
@api_router.post("/sequences/process-now")
async def trigger_scheduler():
    await process_due_sequences()
    return {"status": "success", "message": "Sequence processing triggered"}

# ==================== CALL LOG ENDPOINTS ====================

@api_router.post("/calls/log", response_model=CallLog)
async def log_call(request: CallRequest):
    lead = await get_lead_by_id(request.lead_id)
    call_log = CallLog(
        lead_id=request.lead_id,
        brand_id=lead.brand_id,
        phone_number=lead.phone,
        status="completed",
        notes=request.notes or ""
    )
    doc = call_log.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.call_logs.insert_one(doc)
    return call_log

@api_router.get("/calls/history/{lead_id}", response_model=List[CallLog])
async def get_call_history(lead_id: str):
    docs = await db.call_logs.find({"lead_id": lead_id}, {"_id": 0}).sort("created_at", -1).to_list(100)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [CallLog(**doc) for doc in docs]

@api_router.get("/calls/history", response_model=List[CallLog])
async def get_all_call_history(brand_id: Optional[str] = None):
    query = {}
    if brand_id:
        query['brand_id'] = brand_id
    docs = await db.call_logs.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [CallLog(**doc) for doc in docs]

# ==================== WHATSAPP ENDPOINTS ====================

@api_router.post("/whatsapp/send")
async def send_whatsapp(request: WhatsAppMessageRequest):
    lead = await get_lead_by_id(request.lead_id)
    
    whatsapp_msg = WhatsAppMessage(
        lead_id=request.lead_id,
        brand_id=lead.brand_id,
        phone_number=lead.phone,
        message=request.message,
        direction="outbound",
        status="pending" if not TWILIO_WHATSAPP_NUMBER else "sent"
    )
    doc = whatsapp_msg.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.whatsapp_messages.insert_one(doc)
    
    return {
        "status": whatsapp_msg.status,
        "message": "WhatsApp message saved (Twilio integration pending setup)" if not TWILIO_WHATSAPP_NUMBER else "WhatsApp sent",
        "message_id": whatsapp_msg.id
    }

@api_router.get("/whatsapp/history/{lead_id}", response_model=List[WhatsAppMessage])
async def get_whatsapp_history(lead_id: str):
    docs = await db.whatsapp_messages.find({"lead_id": lead_id}, {"_id": 0}).sort("created_at", -1).to_list(100)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [WhatsAppMessage(**doc) for doc in docs]

@api_router.get("/whatsapp/history", response_model=List[WhatsAppMessage])
async def get_all_whatsapp_history(brand_id: Optional[str] = None):
    query = {}
    if brand_id:
        query['brand_id'] = brand_id
    docs = await db.whatsapp_messages.find(query, {"_id": 0}).sort("created_at", -1).to_list(1000)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [WhatsAppMessage(**doc) for doc in docs]

# ==================== LEAD NOTES ENDPOINTS ====================

@api_router.post("/leads/{lead_id}/notes", response_model=LeadNote)
async def add_lead_note(lead_id: str, note: LeadNoteCreate, current_user: dict = Depends(get_current_user)):
    await get_lead_by_id(lead_id)  # Verify lead exists
    
    note_obj = LeadNote(
        lead_id=lead_id,
        content=note.content,
        author=current_user.get("name", ""),
        author_id=current_user.get("id", "")
    )
    doc = note_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.lead_notes.insert_one(doc)
    return note_obj

@api_router.get("/leads/{lead_id}/notes", response_model=List[LeadNote])
async def get_lead_notes(lead_id: str):
    docs = await db.lead_notes.find({"lead_id": lead_id}, {"_id": 0}).sort("created_at", -1).to_list(100)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [LeadNote(**doc) for doc in docs]

@api_router.delete("/notes/{note_id}", dependencies=[Depends(get_current_user)])
async def delete_note(note_id: str):
    result = await db.lead_notes.delete_one({"id": note_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Note not found")
    return {"status": "success"}

# ==================== BRAND CUSTOM FIELDS ENDPOINTS ====================

@api_router.post("/brands/{brand_id}/custom-fields", response_model=BrandCustomField)
async def create_custom_field(brand_id: str, field: BrandCustomFieldCreate, current_user: dict = Depends(get_current_user)):
    field_data = field.model_dump()
    field_data['brand_id'] = brand_id
    field_obj = BrandCustomField(**field_data)
    doc = field_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.brand_custom_fields.insert_one(doc)
    return field_obj

@api_router.get("/brands/{brand_id}/custom-fields", response_model=List[BrandCustomField])
async def get_custom_fields(brand_id: str):
    docs = await db.brand_custom_fields.find({"brand_id": brand_id}, {"_id": 0}).to_list(100)
    for doc in docs:
        if isinstance(doc['created_at'], str):
            doc['created_at'] = datetime.fromisoformat(doc['created_at'])
    return [BrandCustomField(**doc) for doc in docs]

@api_router.delete("/custom-fields/{field_id}", dependencies=[Depends(get_current_user)])
async def delete_custom_field(field_id: str):
    result = await db.brand_custom_fields.delete_one({"id": field_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Custom field not found")
    return {"status": "success"}

# ==================== CSV/EXCEL UPLOAD ====================

@api_router.post("/leads/upload")
async def upload_leads(
    file: UploadFile = File(...),
    brand_id: str = Form(...),
    brand_name: str = Form(...),
    funnel_stage: str = Form(...),
    auto_create_columns: bool = Form(False),
    current_user: dict = Depends(get_current_user)
):
    """Upload CSV or Excel file with leads, auto-assigned to specified brand + funnel stage.
    
    If auto_create_columns=True, extra columns will be auto-created as brand custom fields.
    """
    content = await file.read()
    
    # Parse file based on extension
    filename = file.filename.lower()
    try:
        if filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(content))
        elif filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(io.BytesIO(content))
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format. Use CSV or Excel.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")
    
    # Keep original column names for custom fields, but normalize for matching
    original_columns = list(df.columns)
    df.columns = [str(c).strip().lower() for c in df.columns]
    
    # Map common column name variations
    column_map = {
        'name': ['name', 'full name', 'full_name', 'lead name', 'lead_name', 'contact name'],
        'email': ['email', 'email address', 'email_address', 'e-mail'],
        'phone': ['phone', 'phone number', 'phone_number', 'mobile', 'contact', 'tel', 'telephone'],
        'notes': ['notes', 'comments', 'remarks', 'description']
    }
    
    def find_column(possible_names):
        for name in possible_names:
            if name in df.columns:
                return name
        return None
    
    name_col = find_column(column_map['name'])
    email_col = find_column(column_map['email'])
    phone_col = find_column(column_map['phone'])
    notes_col = find_column(column_map['notes'])
    
    if not name_col or not email_col:
        raise HTTPException(
            status_code=400, 
            detail=f"Required columns missing. Need 'name' and 'email'. Found: {list(df.columns)}"
        )
    
    # Identify extra columns (those that become custom_fields)
    reserved_cols = {name_col, email_col, phone_col, notes_col}
    reserved_cols.discard(None)
    extra_cols = [c for c in df.columns if c not in reserved_cols]
    
    # Auto-create brand custom fields if requested
    created_columns = []
    if auto_create_columns and extra_cols:
        # Get existing brand columns
        existing = await db.brand_custom_fields.find({"brand_id": brand_id}, {"_id": 0, "field_name": 1}).to_list(100)
        existing_names = {e['field_name'].lower() for e in existing}
        
        # Map normalized -> original column name
        normalized_to_original = {str(c).strip().lower(): c for c in original_columns}
        
        for col in extra_cols:
            original_name = normalized_to_original.get(col, col)
            if col not in existing_names:
                field_obj = BrandCustomField(
                    brand_id=brand_id,
                    field_name=original_name,
                    field_type="text",
                    options=[],
                    required=False
                )
                doc = field_obj.model_dump()
                doc['created_at'] = doc['created_at'].isoformat()
                await db.brand_custom_fields.insert_one(doc)
                created_columns.append(original_name)
    
    # Process rows
    created = 0
    skipped = 0
    errors = []
    
    # Map normalized column name -> original column name for custom_fields keys
    normalized_to_original = {str(c).strip().lower(): c for c in original_columns}
    
    for idx, row in df.iterrows():
        try:
            name = str(row.get(name_col, '')).strip()
            email = str(row.get(email_col, '')).strip().lower()
            phone = str(row.get(phone_col, '')).strip() if phone_col else ''
            notes = str(row.get(notes_col, '')).strip() if notes_col else ''
            
            if not name or not email or email == 'nan':
                skipped += 1
                continue
            
            # Build custom fields from extra columns - use ORIGINAL column names as keys
            custom_fields = {}
            for col in extra_cols:
                val = row.get(col)
                if pd.notna(val) and str(val).strip() != '':
                    original_key = normalized_to_original.get(col, col)
                    custom_fields[original_key] = str(val).strip()
            
            # Check if email already exists for this brand
            existing = await db.leads.find_one({"email": email, "brand_id": brand_id})
            if existing:
                skipped += 1
                continue
            
            lead_obj = Lead(
                brand_id=brand_id,
                brand_name=brand_name,
                funnel_stage=funnel_stage,
                name=name,
                email=email,
                phone=phone or 'N/A',
                notes=notes,
                tags=['imported'],
                custom_fields=custom_fields
            )
            doc = lead_obj.model_dump()
            doc['created_at'] = doc['created_at'].isoformat()
            doc['updated_at'] = doc['updated_at'].isoformat()
            await db.leads.insert_one(doc)
            
            # Auto-enroll in sequences
            await auto_enroll_in_sequences(lead_obj)
            
            created += 1
        except Exception as e:
            errors.append(f"Row {idx + 2}: {str(e)}")
            skipped += 1
    
    return {
        "status": "success",
        "created": created,
        "skipped": skipped,
        "errors": errors[:10],
        "total_rows": len(df),
        "extra_columns_detected": [normalized_to_original.get(c, c) for c in extra_cols],
        "columns_auto_created": created_columns
    }

@api_router.post("/leads/upload/preview")
async def preview_upload(
    file: UploadFile = File(...),
    brand_id: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    """Preview a CSV/Excel file before uploading - shows columns and row count"""
    content = await file.read()
    filename = file.filename.lower()
    
    try:
        if filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(content))
        elif filename.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(io.BytesIO(content))
        else:
            raise HTTPException(status_code=400, detail="Unsupported file format")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")
    
    original_columns = list(df.columns)
    normalized = [str(c).strip().lower() for c in original_columns]
    
    column_map = {
        'name': ['name', 'full name', 'full_name', 'lead name', 'lead_name', 'contact name'],
        'email': ['email', 'email address', 'email_address', 'e-mail'],
        'phone': ['phone', 'phone number', 'phone_number', 'mobile', 'contact', 'tel', 'telephone'],
        'notes': ['notes', 'comments', 'remarks', 'description']
    }
    
    detected = {}
    for key, variations in column_map.items():
        for i, col in enumerate(normalized):
            if col in variations:
                detected[key] = original_columns[i]
                break
    
    detected_cols = set(detected.values())
    extra_columns = [c for c in original_columns if c not in detected_cols]
    
    # Get existing brand columns
    existing = await db.brand_custom_fields.find({"brand_id": brand_id}, {"_id": 0, "field_name": 1}).to_list(100)
    existing_names = {e['field_name'].lower() for e in existing}
    
    suggested_new_columns = [c for c in extra_columns if c.lower() not in existing_names]
    
    return {
        "total_rows": len(df),
        "all_columns": original_columns,
        "detected_columns": detected,
        "extra_columns": extra_columns,
        "suggested_new_columns": suggested_new_columns,
        "valid": 'name' in detected and 'email' in detected
    }

@api_router.get("/leads/upload/template")
async def get_upload_template():
    """Get information about the expected CSV/Excel format"""
    return {
        "required_columns": ["name", "email"],
        "optional_columns": ["phone", "notes"],
        "extra_columns": "Any additional columns will be saved as custom_fields",
        "supported_formats": ["CSV (.csv)", "Excel (.xlsx, .xls)"],
        "column_name_variations": {
            "name": ["name", "full name", "lead name", "contact name"],
            "email": ["email", "email address", "e-mail"],
            "phone": ["phone", "phone number", "mobile", "tel", "telephone"]
        }
    }

# ==================== ROOT ====================

@api_router.get("/")
async def root():
    return {"message": "Optima CRM API", "version": "2.0", "resend_configured": bool(RESEND_API_KEY)}

# Include router
app.include_router(api_router)

# Include auth router
auth_router = create_auth_router(db)
app.include_router(auth_router)

# CORS middleware - allow credentials with explicit frontend URL
FRONTEND_URL = os.environ.get('FRONTEND_URL', 'http://localhost:3000')
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=[FRONTEND_URL, "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Start scheduler on startup
@app.on_event("startup")
async def startup_event():
    logger.info("Starting Optima CRM API...")
    logger.info(f"Resend configured: {bool(RESEND_API_KEY)}")
    
    # Seed admin user
    created = await seed_admin(db)
    if created:
        logger.info(f"Admin user created: {os.environ.get('ADMIN_EMAIL')}")
    else:
        logger.info(f"Admin user already exists: {os.environ.get('ADMIN_EMAIL')}")
    
    # Create indexes
    try:
        await db.users.create_index("email", unique=True)
        await db.leads.create_index([("brand_id", 1), ("email", 1)])
    except Exception as e:
        logger.warning(f"Index creation: {e}")
    
    # Start background scheduler
    asyncio.create_task(sequence_scheduler_loop())
    logger.info("Sequence scheduler started")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
