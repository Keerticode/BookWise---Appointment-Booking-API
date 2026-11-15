from datetime import time, datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator

class WorkingHoursCreate(BaseModel) :
    day_of_week : int = Field(gt = 0, le = 6)
    start_time : time
    end_time : time

    @model_validator(mode = "after")
    def validate_time(self):
        if self.end_time <= self.start_time :
            raise ValueError("End time be after start time")
        return self

    
class WorkingHoursUpdate(BaseModel) :
    day_of_week : int = Field(gt = 0, le = 6)
    start_time : time
    end_time : time
    
    @model_validator(mode = "after")
    def validate_time(self):
        if self.end_time <= self.start_time :
            raise ValueError("End time be after start time")
        return self


class WorkingHoursOut(BaseModel) :
    id : int
    provider_id : int
    day_of_week : int
    start_time : time
    end_time : time

    model_config = ConfigDict(from_attributes=True)