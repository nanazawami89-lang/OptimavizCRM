import requests
import json

API_URL = "http://localhost:8001/api"

# Brand funnels configuration
brand_funnels = [
    {
        "brand_id": "optimaviz",
        "brand_name": "Optimaviz",
        "stages": ["Demo Leads", "Free Trial", "Subscribed", "Churned"]
    },
    {
        "brand_id": "taskgo",
        "brand_name": "TaskGo",
        "stages": ["Not on Platform", "Signed Up (unverified)", "Verified", "Active", "Inactive"]
    },
    {
        "brand_id": "idao",
        "brand_name": "IDAO",
        "stages": ["Training Registrant", "Contacted", "Enrolled", "Completed"]
    },
    {
        "brand_id": "optimaclean",
        "brand_name": "OptimaClean",
        "stages": ["Inquiry", "Quote Sent", "Client", "Job Seeker"]
    },
    {
        "brand_id": "nestwise",
        "brand_name": "NestWise",
        "stages": ["Inquiry", "Onboarding", "Active Host", "Inactive"]
    }
]

# Sample leads
sample_leads = [
    # TaskGo leads
    {
        "brand_id": "taskgo",
        "brand_name": "TaskGo",
        "funnel_stage": "Not on Platform",
        "name": "Manuel Menjivar",
        "email": "menjivarg1992@gmail.com",
        "phone": "0402514197",
        "notes": "Interested in commercial cleaning jobs",
        "tags": ["commercial-cleaning", "perth"],
        "custom_fields": {"experience_years": "3", "location": "Perth"}
    },
    {
        "brand_id": "taskgo",
        "brand_name": "TaskGo",
        "funnel_stage": "Not on Platform",
        "name": "Laxmi Prajapati",
        "email": "sulaxmi2016@gmail.com",
        "phone": "610450111230",
        "notes": "Aged care experience",
        "tags": ["aged-care", "nsw"],
        "custom_fields": {"experience_years": "1", "location": "Warwick Farm, NSW"}
    },
    # IDAO leads
    {
        "brand_id": "idao",
        "brand_name": "IDAO",
        "funnel_stage": "Training Registrant",
        "name": "John Smith",
        "email": "john.smith@example.com",
        "phone": "+1234567890",
        "notes": "Registered for data analytics training",
        "tags": ["training", "data-analytics"],
        "custom_fields": {"country": "USA", "consent_to_comms": True}
    },
    # OptimaClean leads
    {
        "brand_id": "optimaclean",
        "brand_name": "OptimaClean",
        "funnel_stage": "Client",
        "name": "Ashlee Kelly",
        "email": "ashlee_kimberley@hotmail.com",
        "phone": "61408587507",
        "notes": "Regular cleaning service client",
        "tags": ["client", "residential"],
        "custom_fields": {"service_type": "Residential Cleaning", "frequency": "Weekly"}
    },
    {
        "brand_id": "optimaclean",
        "brand_name": "OptimaClean",
        "funnel_stage": "Job Seeker",
        "name": "Danilo Ibanez",
        "email": "ibanezdanbell30@gmail.com",
        "phone": "61402369182",
        "notes": "Looking for cleaning work",
        "tags": ["job-seeker", "cleaning"],
        "custom_fields": {"availability": "Full-time"}
    },
    # NestWise leads
    {
        "brand_id": "nestwise",
        "brand_name": "NestWise",
        "funnel_stage": "Active Host",
        "name": "Ndabezinhle Ncube",
        "email": "ncubend@gmail.com",
        "phone": "0772573262",
        "notes": "Active Airbnb host",
        "tags": ["host", "bulawayo"],
        "custom_fields": {"properties": "2", "plan": "BASIC PLAN – $50/month"}
    }
]

def seed_funnels():
    print("Seeding brand funnels...")
    for funnel in brand_funnels:
        try:
            response = requests.post(f"{API_URL}/brand-funnels", json=funnel)
            if response.status_code == 200:
                print(f"✓ Created funnel for {funnel['brand_name']}")
            else:
                print(f"✗ Failed to create funnel for {funnel['brand_name']}: {response.text}")
        except Exception as e:
            print(f"✗ Error creating funnel for {funnel['brand_name']}: {str(e)}")

def seed_leads():
    print("\nSeeding sample leads...")
    for lead in sample_leads:
        try:
            response = requests.post(f"{API_URL}/leads", json=lead)
            if response.status_code == 200:
                print(f"✓ Created lead: {lead['name']} ({lead['brand_name']})")
            else:
                print(f"✗ Failed to create lead {lead['name']}: {response.text}")
        except Exception as e:
            print(f"✗ Error creating lead {lead['name']}: {str(e)}")

if __name__ == "__main__":
    print("Starting data seeding...")
    seed_funnels()
    seed_leads()
    print("\n✅ Seeding complete!")
