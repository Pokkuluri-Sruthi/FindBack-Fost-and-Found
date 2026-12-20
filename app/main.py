from pathlib import Path
import os
import cloudinary
import cloudinary.uploader
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Header
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc
from .database import Base, engine, get_db
from . import models
from .security import hash_password, verify_password, create_token, read_token
from .matching import score

ROOT = Path(__file__).resolve().parent.parent
UPLOADS = ROOT / "uploads"
UPLOADS.mkdir(exist_ok=True)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Intelligent Lost-and-Found API", version="1.0")
app.mount("/uploads", StaticFiles(directory=str(UPLOADS)), name="uploads")

def current_user(authorization: str | None = Header(default=None), db: Session = Depends(get_db)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Please log in")
    uid = read_token(authorization[7:])
    user = db.get(models.User, uid) if uid else None
    if not user:
        raise HTTPException(401, "Invalid or expired session")
    return user

@app.get("/")
def home():
    return FileResponse(ROOT / "frontend" / "index.html")

@app.post("/api/register")
def register(name: str = Form(...), email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    if len(password) < 8:
        raise HTTPException(400, "Password must contain at least 8 characters")
    if db.query(models.User).filter_by(email=email.lower()).first():
        raise HTTPException(409, "Email already registered")
    user = models.User(name=name.strip(), email=email.lower().strip(), password_hash=hash_password(password))
    db.add(user); db.commit(); db.refresh(user)
    return {"message": "Account created", "token": create_token(user.id), "name": user.name}

@app.post("/api/login")
def login(email: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    user = db.query(models.User).filter_by(email=email.lower().strip()).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(401, "Incorrect email or password")
    return {"token": create_token(user.id), "name": user.name}

@app.get("/api/me")
def me(user=Depends(current_user)):
    return {"id": user.id, "name": user.name, "email": user.email}

@app.post("/api/items")
def create_item(
    item_type: str = Form(...), title: str = Form(...), category: str = Form(...),
    description: str = Form(...), location: str = Form(...), event_date: str = Form(...),
    image: UploadFile | None = File(default=None), user=Depends(current_user),
    db: Session = Depends(get_db)
):
    if item_type not in ("lost", "found"):
        raise HTTPException(400, "Type must be lost or found")

    image_path = None

    if image and image.filename:
        suffix = Path(image.filename).suffix.lower()

        if suffix not in {".png", ".jpg", ".jpeg", ".webp"}:
            raise HTTPException(400, "Image must be PNG, JPG or WEBP")

        cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
        api_key = os.getenv("CLOUDINARY_API_KEY")
        api_secret = os.getenv("CLOUDINARY_API_SECRET")

        if not all([cloud_name, api_key, api_secret]):
            raise HTTPException(503, "Image storage is not configured")

        try:
            cloudinary.config(
                cloud_name=cloud_name,
                api_key=api_key,
                api_secret=api_secret,
                secure=True
            )

            image.file.seek(0)

            result = cloudinary.uploader.upload(
                image.file,
                folder="findback/items",
                resource_type="image"
            )

            image_path = result["secure_url"]

        except Exception:
            raise HTTPException(502, "Image upload failed. Please try again.")

    item = models.Item(
        user_id=user.id,
        item_type=item_type,
        title=title.strip(),
        category=category.strip(),
        description=description.strip(),
        location=location.strip(),
        event_date=event_date,
        image_path=image_path
    )

    db.add(item)
    db.commit()
    db.refresh(item)

    return {"message": "Report created", "id": item.id}

@app.get("/api/items")
def list_items(item_type: str | None = None, db: Session = Depends(get_db)):
    q = db.query(models.Item).filter(models.Item.status == "open")
    if item_type in ("lost", "found"):
        q = q.filter(models.Item.item_type == item_type)
    items = q.order_by(desc(models.Item.id)).all()
    return [item_json(x) for x in items]

def item_json(x):
    return {"id": x.id, "user_id": x.user_id, "type": x.item_type, "title": x.title,
        "category": x.category, "description": x.description, "location": x.location,
        "event_date": x.event_date, "image_path": x.image_path, "status": x.status}

@app.get("/api/items/{item_id}/matches")
def matches(item_id: int, db: Session = Depends(get_db)):
    item = db.get(models.Item, item_id)
    if not item:
        raise HTTPException(404, "Item not found")
    opposite = "found" if item.item_type == "lost" else "lost"
    candidates = db.query(models.Item).filter_by(item_type=opposite, status="open").all()
    results = [{"item": item_json(x), "score": score(item, x)} for x in candidates]
    return sorted(results, key=lambda x: x["score"], reverse=True)[:10]

@app.post("/api/items/{item_id}/claims")
def create_claim(item_id: int, message: str = Form(...), user=Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(models.Item, item_id)
    if not item:
        raise HTTPException(404, "Item not found")
    if item.user_id == user.id:
        raise HTTPException(400, "You cannot claim your own report")
    claim = models.Claim(item_id=item_id, claimant_id=user.id, message=message.strip())
    db.add(claim); db.commit()
    return {"message": "Claim submitted for review"}

@app.get("/api/my-claims")
def my_claims(user=Depends(current_user), db: Session = Depends(get_db)):
    claims = db.query(models.Claim).filter_by(claimant_id=user.id).order_by(desc(models.Claim.id)).all()
    return [{"id": c.id, "item_id": c.item_id, "message": c.message, "status": c.status} for c in claims]

@app.get("/api/health")
def health():
    return {"status": "ok"}
app.mount("/", StaticFiles(directory=str(ROOT / "frontend")), name="frontend")
