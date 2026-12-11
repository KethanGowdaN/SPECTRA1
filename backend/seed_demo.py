from app.db import Base,engine,SessionLocal
from app.models import User,Question
from app.security import hash_password
from app.engine import TOPICS
Base.metadata.create_all(engine)
db=SessionLocal()
def user(email,name,role,**kw):
    if not db.query(User).filter_by(email=email).first():
        db.add(User(email=email,name=name,role=role,password_hash=hash_password("ChangeMe123!"),**kw))
user("admin@ghostpaper.local","System Administrator","admin")
for i in range(1,6): user(f"trustee{i}@ghostpaper.local",f"Trustee {i}","trustee")
for i in range(1,41): user(f"setter{i}@ghostpaper.local",f"Setter {i}","setter",setter_code=f"S{i:02d}")
for i in range(1,501): user(f"centre{i:03d}@ghostpaper.local",f"Centre {i:03d}","centre",centre_code=f"C{i:03d}")
if db.query(Question).count()==0:
    # Deterministic demo bank: 3,000 items, 300/topic, 75/setter.
    for i in range(3000):
        topic=TOPICS[i//300]; setter=f"S{(i%40)+1:02d}"
        n=i+1
        db.add(Question(qid=f"Q{n:04d}",topic=topic,setter=setter,difficulty=(i%5)+1,
            question_text=f"Sample {topic} question {n}: select the correct statement.",
            option_a="Option A",option_b="Option B",option_c="Option C",option_d="Option D",answer="A"))
db.commit(); db.close()
print("Demo seeded. All accounts use ChangeMe123! Change these immediately.")
