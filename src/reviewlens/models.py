"""Local model wrappers with explicit CG probability orientation."""
from dataclasses import dataclass,field
from pathlib import Path
import warnings
import joblib
import numpy as np
from sklearn.exceptions import ConvergenceWarning
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

MODEL_IDS=("majority","metadata_logreg","tfidf_logreg","minilm_logreg")

def labels(rows):
    if not rows:
        raise ValueError("Cannot train on empty rows.")
    y=np.asarray([row["y"] for row in rows],dtype=float)
    if not np.all(np.isin(y,[0,1])):
        raise ValueError("Expected OR=0 / CG=1 labels.")
    return y.astype(int)

def cg_probability(estimator,features):
    classes=list(estimator.classes_)
    if 1 not in classes:
        raise ValueError("Estimator has no CG=1 probability column.")
    return np.asarray(estimator.predict_proba(features)[:,classes.index(1)],dtype=float)

@dataclass
class ReviewModel:
    model_id:str
    C:float=1.0
    settings:dict=field(default_factory=dict)
    metadata:dict=field(default_factory=dict)
    vectorizer:object=None
    scaler:object=None
    estimator:object=None
    majority_class:int|None=None
    feature_count:int=0

    def __post_init__(self):
        if self.model_id not in MODEL_IDS:
            raise ValueError("Unknown model ID: "+self.model_id)

    def _metadata_features(self,rows,fit=False):
        numeric=np.asarray([[np.log1p(len(row["text"])),np.log1p(row["n_words"])] for row in rows])
        stars=np.asarray([int(row["rating"]) for row in rows])
        if np.any((stars<1)|(stars>5)):
            raise ValueError("Metadata model requires valid 1–5 ratings.")
        if fit:
            self.scaler=StandardScaler().fit(numeric)
        return np.column_stack([self.scaler.transform(numeric),np.eye(5)[stars-1]])

    def prepare_features(self,rows,*,fit=False,embeddings=None):
        if not rows:
            raise ValueError("Cannot transform an empty population.")
        if self.model_id=="majority":
            return np.zeros((len(rows),1),dtype=np.float32)
        if self.model_id=="metadata_logreg":
            result=self._metadata_features(rows,fit)
        elif self.model_id=="tfidf_logreg":
            if fit:
                params=dict(self.settings.get("tfidf",{}))
                if "ngram_range" in params:params["ngram_range"]=tuple(params["ngram_range"])
                self.vectorizer=TfidfVectorizer(**params)
                result=self.vectorizer.fit_transform([row["text"] for row in rows])
            else:
                result=self.vectorizer.transform([row["text"] for row in rows])
        else:
            if embeddings is None:
                from .embeddings import encode_texts
                embeddings=encode_texts([row["text"] for row in rows],self.settings["embedding"])
            result=np.asarray(embeddings,dtype=np.float32)
            expected=self.settings["embedding"]["dimension"]
            if result.shape!=(len(rows),expected) or not np.all(np.isfinite(result)):
                raise ValueError("Embedding shape/finite check failed.")
        self.feature_count=result.shape[1]
        return result

    def fit_features(self,features,y):
        y=np.asarray(y,dtype=int)
        if len(y)!=features.shape[0] or not len(y):
            raise ValueError("Feature/label population mismatch.")
        if self.model_id=="majority":
            self.majority_class=int(np.sum(y==1)>np.sum(y==0))
            return self
        if set(y)!={0,1}:
            raise ValueError("Learned models need both training source labels.")
        estimator=LogisticRegression(C=self.C,solver=self.settings.get("solver","liblinear"),
            max_iter=self.settings.get("max_iter",2000),random_state=self.settings.get("seed",42))
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always",ConvergenceWarning)
            estimator.fit(features,y)
        if any(issubclass(item.category,ConvergenceWarning) for item in caught):
            raise RuntimeError("Classifier failed to converge within the registered iteration budget.")
        self.estimator=estimator
        return self

    def fit(self,rows,embeddings=None):
        features=self.prepare_features(rows,fit=True,embeddings=embeddings)
        return self.fit_features(features,labels(rows))

    def predict_features(self,features):
        if self.model_id=="majority":
            if self.majority_class is None:raise ValueError("Model is not fitted.")
            return np.full(features.shape[0],float(self.majority_class))
        if self.estimator is None:raise ValueError("Model is not fitted.")
        return cg_probability(self.estimator,features)

    def predict_score(self,rows,embeddings=None):
        return self.predict_features(self.prepare_features(rows,embeddings=embeddings))

    def save(self,path):
        path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        joblib.dump(self,path,compress=3)

    @classmethod
    def load(cls,path):
        result=joblib.load(path)
        if not isinstance(result,cls):raise ValueError("Not a local ReviewLens model artifact.")
        return result

    def feature_contributions(self,row,limit=8):
        if self.model_id!="tfidf_logreg":
            return []
        vector=self.vectorizer.transform([row["text"]]).tocsr()
        contributions=vector.data*self.estimator.coef_[0][vector.indices]
        terms=self.vectorizer.get_feature_names_out()
        order=np.argsort(-np.abs(contributions))[:limit]
        return [{"feature":str(terms[vector.indices[index]]),"contribution_to_cg_logit":float(contributions[index])} for index in order]
