import random, json, string
from collections import Counter
from sqlalchemy import select
from sqlalchemy.orm import Session
from .models import Question,Paper,PaperItem
TOPICS=["Physics","Chemistry","Mathematics","Biology","English","History","Geography","Computer Science","Economics","Reasoning"]
def build_paper(db:Session, paper_id:str, centre:str, release_at):
    bank=list(db.scalars(select(Question)))
    if len(bank)<3000: raise ValueError(f"Question bank has {len(bank)} rows; 3000 required")
    selected=[]; setter_counts=Counter()
    rng=random.SystemRandom()
    for topic in TOPICS:
        pool=[q for q in bank if q.topic==topic]
        # Greedy randomized selection while enforcing max 6 per setter.
        rng.shuffle(pool)
        chosen=[]
        for q in pool:
            if setter_counts[q.setter]<6:
                chosen.append(q); setter_counts[q.setter]+=1
            if len(chosen)==9: break
        if len(chosen)!=9: raise ValueError(f"Cannot satisfy topic/setter constraints for {topic}")
        selected.extend(chosen)
    rng.shuffle(selected)
    p=Paper(paper_id=paper_id,centre_code=centre,status="sealed",release_at=release_at)
    db.add(p); db.flush()
    for pos,q in enumerate(selected,1):
        db.add(PaperItem(paper_id=paper_id,qid=q.qid,pos=pos,display_answer=q.answer))
    return p
def remap_options(question):
    opts=[question.option_a,question.option_b,question.option_c,question.option_d]
    order=list("ABCD"); random.SystemRandom().shuffle(order)
    mapped={letter:opts[i] for i,letter in enumerate(order)}
    answer=order["ABCD".index(question.answer)]
    return mapped,answer
