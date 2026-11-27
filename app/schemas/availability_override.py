from datetime import date, time, datetime
from pydantic import BaseModel, Field, ConfigDict, model_validator

class AvailabilityOverridePeriodCreate(BaseModel) :
    start_time : time
    end_time : time

    @model_validator(mode = "after")
    def validate_time(self):
        if self.end_time <= self.start_time :
            raise ValueError("End must be after starting time")
        return self


class AvailabilityOverrideCreate(BaseModel) :

    date : date
    is_unavailable : bool = False
    periods : list[AvailabilityOverridePeriodCreate] = Field(default_factory = list)


    @model_validator(mode="after")
    def validate_avail(self):

        if self.is_unavailable and self.periods:
            raise ValueError("Unavailable dates cannot have working periods")

        elif not self.is_unavailable and not self.periods:
            raise ValueError("At least one working period is required")

        sorted_periods = sorted(
            self.periods,
            key=lambda period: period.start_time  # equivalent to -->  def get_start_time(period):
            )                                                             # return period.start_time
        

        for i in range(len(sorted_periods) - 1):

            if sorted_periods[i].end_time > sorted_periods[i + 1].start_time:
                raise ValueError("Working periods cannot overlap")

        return self


class AvailabilityOverridePeriodOut(BaseModel) :
    id : int
    override_id : int

    start_time : time
    end_time : time

    model_config = ConfigDict(from_attributes = True)


class AvailabilityOverrideOut(BaseModel) : 
    id : int
    provider_id : int
    date : date
    is_unavailable : bool
    created_at : datetime
    periods : list[AvailabilityOverridePeriodOut]