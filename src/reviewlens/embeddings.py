"""Pinned frozen embeddings with integrity-checked, resumable local caching."""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from .io import ROOT,read_processed,sha256_file,write_json

@lru_cache(maxsize=2)
def _encoder(model_id,revision,max_sequence_length,threads,device):
    import torch
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(threads)
    torch.manual_seed(42)
    model=SentenceTransformer(model_id,revision=revision,cache_folder=str(ROOT/".cache/huggingface"),
                              device=device,trust_remote_code=False)
    model.max_seq_length=max_sequence_length
    model.eval()
    return model

def get_encoder(settings):
    return _encoder(settings["model_id"],settings["revision"],settings["max_sequence_length"],
                    settings["torch_threads"],settings["device"])

def encode_texts(texts,settings):
    if not texts:
        return np.empty((0,settings["dimension"]),dtype=np.float32)
    encoder=get_encoder(settings)
    return np.asarray(encoder.encode(texts,batch_size=settings["batch_size"],show_progress_bar=False,
                      normalize_embeddings=settings["normalize_embeddings"],convert_to_numpy=True),dtype=np.float32)

def cache_identity(rows,settings,processed_sha256):
    return {
        "settings":settings,"processed_sha256":processed_sha256,"rows":len(rows),
        "ordered_ids_sha256":hashlib.sha256("\n".join(row["row_id"] for row in rows).encode()).hexdigest(),
        "texts_sha256":hashlib.sha256(json.dumps([row["text"] for row in rows],ensure_ascii=False,separators=(",",":")).encode()).hexdigest(),
    }

def ensure_cache(rows,settings,cache_dir,processed_sha256,progress=print):
    cache_dir=Path(cache_dir);cache_dir.mkdir(parents=True,exist_ok=True)
    identity=cache_identity(rows,settings,processed_sha256)
    key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
    matrix_path=cache_dir/(key+".npy")
    metadata_path=cache_dir/(key+".json")
    if matrix_path.exists() and metadata_path.exists():
        metadata=json.loads(metadata_path.read_text())
        if metadata["identity"]!=identity or metadata["matrix_sha256"]!=sha256_file(matrix_path):
            raise ValueError("Embedding cache integrity check failed.")
        matrix=np.load(matrix_path,mmap_mode="r")
        if matrix.shape!=(len(rows),settings["dimension"]):raise ValueError("Embedding cache shape mismatch.")
        progress(f"Reusing verified embeddings: {len(rows)} x {matrix.shape[1]}.")
        return matrix,metadata
    partial=cache_dir/(key+".partial.npy")
    checkpoint=cache_dir/(key+".progress.json")
    done=truncated=total_tokens=0
    elapsed_previous=0
    if partial.exists() and checkpoint.exists():
        previous=json.loads(checkpoint.read_text())
        if previous["identity"]!=identity:raise ValueError("Partial embedding cache belongs to another configuration.")
        done=previous["completed"];truncated=previous["truncated"];total_tokens=previous["total_tokens"]
        elapsed_previous=previous["elapsed_seconds"]
        matrix=np.lib.format.open_memmap(partial,mode="r+")
        if matrix.shape!=(len(rows),settings["dimension"]):raise ValueError("Partial cache shape mismatch.")
    elif partial.exists() or checkpoint.exists():
        raise ValueError("Incomplete cache/checkpoint pair; inspect it before retrying.")
    else:
        matrix=np.lib.format.open_memmap(partial,mode="w+",dtype=np.float32,shape=(len(rows),settings["dimension"]))
        write_json(checkpoint,{"identity":identity,"completed":0,"truncated":0,"total_tokens":0,"elapsed_seconds":0})
    encoder=get_encoder(settings)
    started=time.perf_counter()
    for start in range(done,len(rows),512):
        stop=min(start+512,len(rows))
        texts=[row["text"] for row in rows[start:stop]]
        tokenized=encoder.tokenizer(texts,truncation=False,add_special_tokens=True,
                                   return_attention_mask=False,return_token_type_ids=False)
        lengths=[len(ids) for ids in tokenized["input_ids"]]
        truncated+=sum(length>settings["max_sequence_length"] for length in lengths)
        total_tokens+=sum(lengths)
        matrix[start:stop]=encode_texts(texts,settings)
        matrix.flush()
        elapsed=elapsed_previous+time.perf_counter()-started
        write_json(checkpoint,{"identity":identity,"completed":stop,"truncated":truncated,
            "total_tokens":total_tokens,"elapsed_seconds":elapsed})
        progress(f"Embedded {stop}/{len(rows)} reviews ({elapsed:.1f}s encoding; {truncated} exceed token limit).")
    if not np.all(np.isfinite(matrix)):raise ValueError("Non-finite embeddings.")
    norms=np.linalg.norm(matrix,axis=1)
    if settings["normalize_embeddings"] and not np.allclose(norms,1,atol=1e-4):
        raise ValueError("Embedding normalization check failed.")
    del matrix
    partial.replace(matrix_path)
    metadata={"identity":identity,"matrix_sha256":sha256_file(matrix_path),
              "matrix_filename":matrix_path.name,"truncated_reviews":int(truncated),
              "truncation_fraction":truncated/len(rows),"tokens_before_truncation":int(total_tokens),
              "encoding_seconds":elapsed_previous+time.perf_counter()-started,
              "scope":"Frozen encoder only; no task labels used to fit embeddings."}
    write_json(metadata_path,metadata)
    checkpoint.unlink()
    return np.load(matrix_path,mmap_mode="r"),metadata

class EmbeddingLookup:
    def __init__(self,rows,matrix):
        self.position={row["row_id"]:index for index,row in enumerate(rows)}
        if len(self.position)!=len(rows) or matrix.shape[0]!=len(rows):raise ValueError("Cache row population mismatch.")
        self.matrix=matrix
    def for_rows(self,rows):
        return self.matrix[[self.position[row["row_id"]] for row in rows]]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--processed",type=Path,default=ROOT/"data/processed/reviews.csv")
    parser.add_argument("--settings",type=Path,default=ROOT/"configs/models.json")
    parser.add_argument("--cache-dir",type=Path,default=ROOT/".cache/embeddings")
    parser.add_argument("--report",type=Path,default=ROOT/"reports/embedding_cache.json")
    args=parser.parse_args()
    settings=json.loads(args.settings.read_text())["embedding"]
    rows=read_processed(args.processed)
    _,metadata=ensure_cache(rows,settings,args.cache_dir,sha256_file(args.processed))
    write_json(args.report,metadata)
    print("Saved frozen-encoder provenance to",args.report)

if __name__=="__main__":main()
