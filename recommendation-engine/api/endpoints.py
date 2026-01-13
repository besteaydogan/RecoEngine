<<<<<<< HEAD
# api/endpoints.py - PG8000 uyumlu
from fastapi import APIRouter, HTTPException
from database import db
import datetime

router = APIRouter()

@router.get("/users/{user_id}/history")
def get_browsing_history(user_id: str):
    query = """
    SELECT product_id 
    FROM browsing_history 
    WHERE user_id = %s AND is_deleted = FALSE
    ORDER BY viewed_at DESC 
    LIMIT 10
    """
    
    with db.get_cursor() as cursor:
        cursor.execute(query, (user_id,))
        results = cursor.fetchall()
    
    # PG8000 tuple döndürür, dict değil
    products = [row[0] for row in results]
    
    if len(products) < 5:
        products = []
    
    return {
        "user-id": user_id,
        "products": products,
        "type": "personalized"
    }

=======
# api/endpoints.py - PG8000 uyumlu
from fastapi import APIRouter, HTTPException
from database import db
import datetime

router = APIRouter()

@router.get("/users/{user_id}/history")
def get_browsing_history(user_id: str):
    query = """
    SELECT product_id 
    FROM browsing_history 
    WHERE user_id = %s AND is_deleted = FALSE
    ORDER BY viewed_at DESC 
    LIMIT 10
    """
    
    with db.get_cursor() as cursor:
        cursor.execute(query, (user_id,))
        results = cursor.fetchall()
    
    # PG8000 tuple döndürür, dict değil
    products = [row[0] for row in results]
    
    if len(products) < 5:
        products = []
    
    return {
        "user-id": user_id,
        "products": products,
        "type": "personalized"
    }

>>>>>>> feature-kafka
# Diğer endpoint'ler de benzer şekilde...