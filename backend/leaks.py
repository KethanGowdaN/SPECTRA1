import re
from difflib import SequenceMatcher
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Question,PaperItem,Paper
def normalize(s): return re.sub(r"\W+"," ",s.lower()).strip()
def analyse(db:Session, leaked_text:str):
    chunks=[normalize(x) for x in re.split(r"(?<=[?.!])\s+|\n+",leaked_text) if len(x.strip())>15]
    qs=list(db.scalars(select(Question)))
    matches=[]
    for q in qs:
        source=normalize(q.question_text)
        best=max((SequenceMatcher(None,chunk,source).ratio() for chunk in chunks),default=0)
        if best>=0.72: matches.append({"qid":q.qid,"similarity":round(best,3),"setter":q.setter,"topic":q.topic})
    matches.sort(key=lambda x:x["similarity"],reverse=True)
    papers={}
    for m in matches:
        for pid in db.scalars(select(PaperItem.paper_id).where(PaperItem.qid==m["qid"])):
            papers[pid]=papers.get(pid,0)+1
    return {"matches":matches[:50],"candidate_papers":sorted(papers.items(),key=lambda x:x[1],reverse=True)[:10],
            "confidence":"low" if len(matches)<3 else "moderate" if len(matches)<8 else "high",
            "limitations":["Similarity is a lead, not proof of leakage.","Edited, translated, mixed-source and fabricated text can cause false negatives/positives."]}
