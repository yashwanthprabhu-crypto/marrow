import re
from copy import deepcopy
from datetime import datetime


ASCENDING = 1
DESCENDING = -1


class FakeInsertManyResult:
    def __init__(self, inserted_ids):
        self.inserted_ids = inserted_ids


class FakeCollection:
    """
    Minimal in-memory stand-in for the pymongo Collection API used by this project.
    Supports:
    - create_index (no-op)
    - insert_many
    - bulk_write (supports UpdateOne upserts used by ingestion)
    - aggregate with [$match, $sort, $skip, $limit]
    - count_documents
    """

    def __init__(self):
        self._docs = []
        self._id_counter = 1

    def create_index(self, *args, **kwargs): 
        return "fake_index"

    def insert_many(self, docs, ordered=False):  
        inserted_ids = []
        for d in docs:
            doc = deepcopy(d)
            doc["_id"] = self._id_counter
            self._id_counter += 1
            self._docs.append(doc)
            inserted_ids.append(doc["_id"])
        return FakeInsertManyResult(inserted_ids)

    def bulk_write(self, ops, ordered=False):  
       
        for op in ops:
            flt = getattr(op, "_filter", None)
            upd = getattr(op, "_doc", None)
            upsert = bool(getattr(op, "_upsert", False))
            if not isinstance(flt, dict) or not isinstance(upd, dict):
                continue

            match_idx = None
            for i, d in enumerate(self._docs):
                ok = True
                for k, v in flt.items():
                    if d.get(k) != v:
                        ok = False
                        break
                if ok:
                    match_idx = i
                    break

            set_doc = upd.get("$set", {})
            soi_doc = upd.get("$setOnInsert", {})

            if match_idx is not None:
                self._docs[match_idx].update(deepcopy(set_doc))
            elif upsert:
                new_doc = {}
                new_doc.update(deepcopy(soi_doc))
                new_doc.update(deepcopy(set_doc))
                new_doc["_id"] = self._id_counter
                self._id_counter += 1
                self._docs.append(new_doc)

    def count_documents(self, query):
        return len([d for d in self._docs if _match_query(d, query)])

    def aggregate(self, pipeline):
        docs = [deepcopy(d) for d in self._docs]
        for stage in pipeline:
            if "$match" in stage:
                q = stage["$match"]
                docs = [d for d in docs if _match_query(d, q)]
            elif "$sort" in stage:
                spec = stage["$sort"]
                # single-key sorts in our app
                (key, direction), = spec.items()
                reverse = direction == DESCENDING

                def sort_key(doc):
                    v = doc.get(key)
                    # Ensure datetimes sort consistently; None last.
                    if isinstance(v, datetime):
                        return (0, v)
                    if v is None:
                        return (1, None)
                    return (0, v)

                docs.sort(key=sort_key, reverse=reverse)
            elif "$skip" in stage:
                n = int(stage["$skip"])
                docs = docs[n:]
            elif "$limit" in stage:
                n = int(stage["$limit"])
                docs = docs[:n]
        return docs


class FakeDB:
    def __init__(self, collection):
        self._collection = collection

    def __getitem__(self, name):  
        return self._collection


class FakeMongoClient:
    def __init__(self, *args, **kwargs): 
        self._collection = FakeCollection()
        self._db = FakeDB(self._collection)

    def __getitem__(self, name):  
        return self._db

    def close(self):
        return None


def _match_query(doc, query):
    if not query:
        return True
    if "$and" in query:
        return all(_match_query(doc, q) for q in query["$and"])
    if "$or" in query:
        return any(_match_query(doc, q) for q in query["$or"])

    for k, cond in query.items():
        if isinstance(cond, dict):
            # regex contains
            if "$regex" in cond:
                pat = cond["$regex"]
                flags = re.IGNORECASE if cond.get("$options") == "i" else 0
                if not re.search(pat, str(doc.get(k, "")), flags=flags):
                    return False
                continue
            # in
            if "$in" in cond:
                wanted = cond["$in"]
                v = doc.get(k)
                if isinstance(v, list):
                    if not any(x in wanted for x in v):
                        return False
                else:
                    if v not in wanted:
                        return False
                continue
            # range
            gte = cond.get("$gte")
            lte = cond.get("$lte")
            v = doc.get(k)
            if gte is not None and (v is None or v < gte):
                return False
            if lte is not None and (v is None or v > lte):
                return False
            continue

        # exact match
        if doc.get(k) != cond:
            return False
    return True

