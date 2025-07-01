import pytest
from pydantic import ValidationError
from flync.flync_model import FlyncBaseModel
from flync.helper_models import UniqueName

class TModel(FlyncBaseModel, UniqueName):
    pass

class TModel2(FlyncBaseModel, UniqueName):
    pass

class TestUniqueNames:
    
    @pytest.fixture(autouse=True, scope="function")
    def clear_test_model_names(self):
        yield
        UniqueName.NAMES = set()
        
    def test_ecu_port_name_must_be_unique(self):
        with pytest.raises(ValidationError):
            t1 = TModel(name="1")
            t2 = TModel(name="1")
            
    def test_ecu_port_name_must_allow_different_names(self):
        t1 = TModel(name="1")
        t2 = TModel(name="2")
        assert TModel.NAMES == {"TModel.1", "TModel.2"}
        
    def test_different_classes_must_allow_same_name(self):
        t1 = TModel(name="1")
        t2 = TModel2(name="1")
        assert TModel.NAMES == {"TModel.1", "TModel2.1"}