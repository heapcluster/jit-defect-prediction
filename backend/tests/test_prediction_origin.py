from types import SimpleNamespace
from unittest.mock import Mock

from app.models import Dataset, Model
from app.schemas import SourceRef
from app.services.prediction_origin import project_notice


def test_notice_tracks_project_and_owner():
    db = Mock()
    user = SimpleNamespace(user_id="u")
    model = Model(owner_user_id="u", train_dataset_id="train", version_key="job_train")
    train = Dataset(dataset_id="train", owner_user_id="u", name="train", repo_name="a/lib",
                    repo_url="https://github.com/a/lib", platform="github")
    target = Dataset(dataset_id="data", owner_user_id="u", name="target", repo_name="b/app",
                     repo_url="https://github.com/b/app", platform="github")
    split = Dataset(dataset_id="test", owner_user_id="u", source_type="split",
                    parent_dataset_id="data")
    records = {"m": model, "train": train, "data": target, "test": split}
    db.get.side_effect = lambda cls, key: records.get(key)

    def notice():
        return project_notice(db, user, "m", SourceRef(kind="dataset", id="test"))

    assert "a/lib" in notice() and "b/app" in notice()
    split.parent_dataset_id = "train"
    assert notice() is None
    split.parent_dataset_id = "data"
    target.repo_name, target.repo_url = "A/Lib", train.repo_url
    assert notice() is None
    train.repo_url = target.repo_url = None
    train.repo_name = target.repo_name = "external/abc"
    assert notice() is None
    target.repo_name = "external/def"
    assert "请核对" in notice() and "external/" not in notice()
    target.owner_user_id = "other"
    assert notice() is None
    target.owner_user_id = "u"
    model.train_dataset_id, model.version_key = None, "mdl_upload"
    assert notice() is None
