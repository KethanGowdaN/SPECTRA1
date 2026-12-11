from fastapi import FastAPI,Depends,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select,func
from datetime import datetime,timezone
import json
from .db import Base,engine,get_db
from .models import User,Question,Paper,PaperItem,Approval,AuditEvent,LeakReport
from .schemas import LoginIn,QuestionIn,GenerateIn,ApproveIn,LeakIn
from .security import verify_password,make_token,current_user,require_roles
from .engine import build_paper
from .audit import record
from .leaks import analyse
from .crypto import offline_token
app=FastAPI(title="GHOST PAPER API",version="1.0.0")
app.add_middleware(CORSMiddleware,allow_origins=["*"],allow_credentials=True,allow_methods=["*"],allow_headers=["*"])
@app.on_event("startup")
def startup(): Base.metadata.create_all(bind=engine)
@app.get("/api/health")
def health(): return {"status":"ok","service":"ghost-paper"}
@app.post("/api/auth/login")
def login(data:LoginIn,db:Session=Depends(get_db)):
    u=db.scalar(select(User).where(User.email==data.email))
    if not u or not verify_password(data.password,u.password_hash): raise HTTPException(401,"Invalid credentials")
    return {"access_token":make_token(u),"token_type":"bearer","user":{"id":u.id,"name":u.name,"email":u.email,"role":u.role}}
@app.get("/api/me")
def me(u=Depends(current_user)): return {"id":u.id,"name":u.name,"email":u.email,"role":u.role}
@app.get("/api/dashboard")
def dashboard(db:Session=Depends(get_db),u=Depends(current_user)):
    return {"questions":db.scalar(select(func.count()).select_from(Question)),"papers":db.scalar(select(func.count()).select_from(Paper)),
            "centres":db.scalar(select(func.count()).select_from(User).where(User.role=="centre")),
            "pending_approvals":db.scalar(select(func.count()).select_from(Paper).where(Paper.status=="sealed")),
            "recent_papers":[{"paper_id":p.paper_id,"centre_code":p.centre_code,"status":p.status,"release_at":p.release_at.isoformat()} for p in db.scalars(select(Paper).order_by(Paper.created_at.desc()).limit(8))]}
@app.post("/api/questions")
def add_question(data:QuestionIn,db:Session=Depends(get_db),u=Depends(require_roles("admin","setter"))):
    if u.role=="setter" and u.setter_code!=data.setter: raise HTTPException(403,"Cannot submit for another setter")
    if db.get(Question,data.qid): raise HTTPException(409,"Question ID exists")
    q=Question(**data.model_dump()); db.add(q); record(db,u,"question.created",q.qid); db.commit(); return {"created":q.qid}
@app.get("/api/questions")
def list_questions(topic:str|None=None,db:Session=Depends(get_db),u=Depends(current_user)):
    stmt=select(Question)
    if topic: stmt=stmt.where(Question.topic==topic)
    rows=list(db.scalars(stmt.limit(200)))
    return [{"qid":q.qid,"topic":q.topic,"setter":q.setter,"difficulty":q.difficulty,"question_text":q.question_text} for q in rows]
@app.post("/api/papers/generate")
def generate(data:GenerateIn,db:Session=Depends(get_db),u=Depends(require_roles("admin"))):
    if data.release_at.tzinfo is None: raise HTTPException(400,"release_at must include timezone")
    try: p=build_paper(db,f"P{db.query(Paper).count()+1:03d}",data.centre_code,data.release_at)
    except ValueError as e: db.rollback(); raise HTTPException(400,str(e))
    record(db,u,"paper.generated",p.paper_id,{"centre":p.centre_code}); db.commit()
    return {"paper_id":p.paper_id,"status":p.status,"items":90}
@app.get("/api/papers")
def papers(db:Session=Depends(get_db),u=Depends(current_user)):
    stmt=select(Paper)
    if u.role=="centre": stmt=stmt.where(Paper.centre_code==u.centre_code)
    return [{"paper_id":p.paper_id,"centre_code":p.centre_code,"status":p.status,"release_at":p.release_at.isoformat()} for p in db.scalars(stmt.order_by(Paper.created_at.desc()).limit(500))]
@app.post("/api/papers/{paper_id}/approve")
def approve(paper_id:str,data:ApproveIn,db:Session=Depends(get_db),u=Depends(require_roles("trustee"))):
    p=db.get(Paper,paper_id)
    if not p: raise HTTPException(404,"Paper not found")
    old=db.scalar(select(Approval).where(Approval.paper_id==paper_id,Approval.trustee_id==u.id))
    if old: raise HTTPException(409,"Trustee has already voted")
    db.add(Approval(paper_id=paper_id,trustee_id=u.id,approved=data.approved))
    record(db,u,"paper.approval",paper_id,{"approved":data.approved}); db.commit()
    yes=db.scalar(select(func.count()).select_from(Approval).where(Approval.paper_id==paper_id,Approval.approved==True))
    return {"paper_id":paper_id,"approvals":yes,"required":3,"authorized":yes>=3}
@app.post("/api/papers/{paper_id}/release")
def release(paper_id:str,db:Session=Depends(get_db),u=Depends(require_roles("admin"))):
    p=db.get(Paper,paper_id)
    if not p: raise HTTPException(404,"Paper not found")
    yes=db.scalar(select(func.count()).select_from(Approval).where(Approval.paper_id==paper_id,Approval.approved==True))
    if yes<3: raise HTTPException(403,"Three trustee approvals required")
    if datetime.now(timezone.utc)<p.release_at.replace(tzinfo=timezone.utc): raise HTTPException(403,"Release time has not arrived")
    p.status="released"; record(db,u,"paper.released",paper_id,{"approvals":yes}); db.commit()
    return {"released":True,"paper_id":paper_id}
@app.get("/api/centres/{paper_id}/retrieve")
def retrieve(paper_id:str,db:Session=Depends(get_db),u=Depends(require_roles("centre"))):
    p=db.get(Paper,paper_id)
    if not p or p.centre_code!=u.centre_code: raise HTTPException(404,"Assigned paper not found")
    yes=db.scalar(select(func.count()).select_from(Approval).where(Approval.paper_id==paper_id,Approval.approved==True))
    if yes<3 or datetime.now(timezone.utc)<p.release_at.replace(tzinfo=timezone.utc): raise HTTPException(403,"Paper is not authorized for release")
    rows=db.execute(select(PaperItem,Question).join(Question,PaperItem.qid==Question.qid).where(PaperItem.paper_id==paper_id).order_by(PaperItem.pos)).all()
    record(db,u,"paper.retrieved",paper_id); db.commit()
    return {"paper_id":paper_id,"questions":[{"pos":i.pos,"qid":q.qid,"topic":q.topic,"question":q.question_text,"options":{"A":q.option_a,"B":q.option_b,"C":q.option_c,"D":q.option_d}} for i,q in rows]}
@app.post("/api/leaks/analyse")
def leak(data:LeakIn,db:Session=Depends(get_db),u=Depends(require_roles("admin","investigator"))):
    result=analyse(db,data.text); db.add(LeakReport(submitted_text=data.text,result_json=json.dumps(result))); record(db,u,"leak.analysed","new",{"matches":len(result["matches"])}); db.commit(); return result
@app.get("/api/audit")
def audit(db:Session=Depends(get_db),u=Depends(require_roles("admin","investigator"))):
    rows=list(db.scalars(select(AuditEvent).order_by(AuditEvent.id.desc()).limit(100)))
    return [{"id":x.id,"action":x.action,"object_id":x.object_id,"created_at":x.created_at.isoformat(),"event_hash":x.event_hash,"previous_hash":x.previous_hash} for x in rows]
@app.get("/api/stats/validation")
def validation(db:Session=Depends(get_db),u=Depends(current_user)):
    bad_topic=db.execute(select(PaperItem.paper_id,Question.topic,func.count()).join(Question).group_by(PaperItem.paper_id,Question.topic).having(func.count()!=9)).all()
    bad_setter=db.execute(select(PaperItem.paper_id,Question.setter,func.count()).join(Question).group_by(PaperItem.paper_id,Question.setter).having(func.count()>6)).all()
    return {"topic_rule_violations":len(bad_topic),"setter_rule_violations":len(bad_setter)}
