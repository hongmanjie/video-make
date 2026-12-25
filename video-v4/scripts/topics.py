"""Editorial pitches use stable topic IDs. Only actual productions reserve a number."""
import json
import re
from pathlib import Path


def valid_title(title):
    # Keep a short, file-safe product name on the cover when it is the subject.
    return isinstance(title, str) and bool(re.fullmatch(r"[\u3400-\u9fff]{4,5}|[a-zA-Z][a-zA-Z0-9]{1,9}",title))


def finished(row):
    return row.get("productionComplete") or row.get("status") in ("completed", "published", "delivered")


def catalog(root):
    def read(name):
        return json.loads((Path(root)/"curriculum"/(name+".json")).read_text(encoding="utf-8-sig"))
    library = read("knowledge")["episodes"]
    pitches = read("pitches")
    weights = pitches["weights"]
    if len(weights) != 4 or any(type(w) is not int or w <= 0 for w in weights):
        raise ValueError("Provide four positive pitch weights")
    pool = {}
    ids = {item["number"] for item in library}
    for item in pitches["pitches"]:
        topic = item["topicId"]
        if not re.fullmatch("[a-z0-9]+(?:-[a-z0-9]+)*",topic) or topic in pool:
            raise ValueError("Invalid or duplicate topic " + topic)
        if not valid_title(item["title"]):
            raise ValueError("Use a short product name or 4–5 Chinese characters for "+topic)
        for key in ("question","firstFrame","experiment","viewerTest","takeaway","visual"):
            if not item.get(key,"").strip():
                raise ValueError(f"Complete {key} for {topic}")
        scores = item["scores"]
        if len(scores)!=4 or any(type(s) is not int or not 1<=s<=5 for s in scores):
            raise ValueError("Score four criteria from 1 to 5 for "+topic)
        if not set(item["knowledge"]) <= ids:
            raise ValueError("Unknown knowledge reference for "+topic)
        pool[topic] = dict(item, score=sum(a*b for a,b in zip(scores,weights)), ready=True)
    for row in library:
        topic = row["lessonId"].split("-",1)[1]
        pool.setdefault(topic,dict(topicId=topic,title=row["title"],knowledge=[row["number"]],
            question=row.get("advertisedQuestion") or row["goal"],experiment=row.get("animationIdea"),
            takeaway=row.get("standaloneOutcome"),ready=False,score=0))
    return pool


def choices(course, pool):
    entries = {e["topicId"]:e for e in course["episodes"]}
    if len(entries)!=len(course["episodes"]):
        raise ValueError("Duplicate production topic IDs")
    number = max((e["number"] for e in entries.values()),default=0)+1
    options = []
    candidates = dict(pool)
    for topic, entry in entries.items():
        if topic not in candidates:
            candidates[topic]=dict(topicId=topic,title=entry["title"],score=0,ready=False,
                                   question=entry.get("advertisedQuestion",entry["title"]))
    for topic, pitch in candidates.items():
        row = entries.get(topic)
        if row and finished(row):
            continue
        existing = row or dict(number=number,lessonId=f"{number:03d}-{topic}",status="candidate")
        options.append(dict(pitch,title=existing.get("title",pitch.get("title","")),lessonId=existing["lessonId"],number=existing["number"],
            status=existing["status"],resume=bool(row),active=bool(row and topic==course.get("activeTopic"))))
    return sorted(options,key=lambda p:(not p["active"],not p["ready"],-p["score"],p["topicId"]))


def choose(options, topic=None):
    if topic:
        match = next((p for p in options if p["topicId"]==topic),None)
        if not match:
            raise ValueError("Unknown or already completed topic: "+topic)
        return match
    return next((p for p in options if p["active"] or p["ready"] or p["resume"]),None)


def register(course, episode_id, title, pitch=None):
    number = int(episode_id[:3])
    topic = episode_id[4:]
    if any(row["number"]==number or row["topicId"]==topic for row in course["episodes"]):
        raise ValueError("Number or topic already registered. Resume it or use the next free number.")
    if number!=max((e["number"] for e in course["episodes"]),default=0)+1:
        raise ValueError("Use the next free production number, independent of the knowledge index")
    entry = dict(lessonId=episode_id,number=number,title=title,topicId=topic,
                 module="独立实验",status="draft",productionComplete=False)
    if pitch:
        entry.update(knowledge=pitch["knowledge"],advertisedQuestion=pitch["question"])
    course["episodes"].append(entry)
    course["activeTopic"]=topic
    return entry

def propose(course, pool, topic, title, question):
    """Preview is in-memory. Only start reserves an ID and stores a pitch."""
    if not re.fullmatch('[a-z0-9]+(?:-[a-z0-9]+)*',topic) or len(topic)>65 or not valid_title(title) or not question.strip():
        raise ValueError('New ideas require a stable English slug, a short product name or Chinese theme, and the original topic')
    if topic in pool or any(row["topicId"]==topic for row in course["episodes"]):
        raise ValueError('Topic ID already exists. Use --topic alone to resume or choose a distinct slug for another idea.')
    pool[topic]=dict(topicId=topic,title=title,question=question.strip(),userIdea=question,ready=True,knowledge=[],score=0,origin='user')
