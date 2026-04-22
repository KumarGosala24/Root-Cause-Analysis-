# from fastapi import APIRouter
# router = APIRouter()

# @router.get("/health")
# async def health():
#     return {"status": "ok", "service": "rca-api"}



from fastapi import APIRouter
router = APIRouter()

# Change from "/health" to "" because the prefix in main.py is already "/api/health"
@router.get("") 
async def health():
    return {"status": "ok", "service": "rca-api"}

# print(user.non_existent_field)