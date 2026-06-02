from pydantic import BaseModel,Field,field_validator

import datetime

import uuid

from typing import Any, Dict, List,Optional,Tuple,Union

import re

class Activities(BaseModel):
    user_id: Optional[Union[int, float]]=None
    activity_type: str
    duration_minutes: int
    calories_burned: Optional[Union[int, float]]=None
    intensity: Optional[str]=None
    notes: Optional[str]=None
    logged_at_dt: Optional[Any]=None


class ReadActivities(BaseModel):
    user_id: Optional[Union[int, float]]=None
    activity_type: str
    duration_minutes: int
    calories_burned: Optional[Union[int, float]]=None
    intensity: Optional[str]=None
    notes: Optional[str]=None
    logged_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class FoodLibrary(BaseModel):
    name: str
    brand: Optional[str]=None
    serving_size: Optional[str]=None
    calories_per_serving: Optional[Union[int, float]]=None
    protein_g: Optional[float]=None
    carbs_g: Optional[float]=None
    fats_g: Optional[float]=None
    created_at_dt: Optional[Any]=None


class ReadFoodLibrary(BaseModel):
    name: str
    brand: Optional[str]=None
    serving_size: Optional[str]=None
    calories_per_serving: Optional[Union[int, float]]=None
    protein_g: Optional[float]=None
    carbs_g: Optional[float]=None
    fats_g: Optional[float]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class HealthMetrics(BaseModel):
    user_id: Optional[Union[int, float]]=None
    metric_type: str
    value: float
    unit: Optional[str]=None
    recorded_at_dt: Optional[Any]=None


class ReadHealthMetrics(BaseModel):
    user_id: Optional[Union[int, float]]=None
    metric_type: str
    value: float
    unit: Optional[str]=None
    recorded_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class NutritionLogs(BaseModel):
    user_id: Optional[Union[int, float]]=None
    meal_type: str
    food_name: str
    calories: int
    protein_g: Optional[float]=None
    carbs_g: Optional[float]=None
    fats_g: Optional[float]=None
    serving_size: Optional[str]=None
    logged_at_dt: Optional[Any]=None


class ReadNutritionLogs(BaseModel):
    user_id: Optional[Union[int, float]]=None
    meal_type: str
    food_name: str
    calories: int
    protein_g: Optional[float]=None
    carbs_g: Optional[float]=None
    fats_g: Optional[float]=None
    serving_size: Optional[str]=None
    logged_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Profiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    date_of_birth: Optional[str]=None
    gender: Optional[str]=None
    height_cm: Optional[Union[int, float]]=None
    weight_kg: Optional[float]=None
    activity_level: Optional[str]=None
    goal_type: Optional[str]=None
    daily_calorie_target: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None


class ReadProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str
    date_of_birth: Optional[str]=None
    gender: Optional[str]=None
    height_cm: Optional[Union[int, float]]=None
    weight_kg: Optional[float]=None
    activity_level: Optional[str]=None
    goal_type: Optional[str]=None
    daily_calorie_target: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    updated_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserAchievements(BaseModel):
    user_id: Optional[Union[int, float]]=None
    badge_name: str
    badge_description: Optional[str]=None
    earned_at_dt: Optional[Any]=None


class ReadUserAchievements(BaseModel):
    user_id: Optional[Union[int, float]]=None
    badge_name: str
    badge_description: Optional[str]=None
    earned_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class UserGoals(BaseModel):
    user_id: Optional[Union[int, float]]=None
    goal_category: str
    target_value: float
    unit: Optional[str]=None
    deadline_dt: Optional[Any]=None
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None


class ReadUserGoals(BaseModel):
    user_id: Optional[Union[int, float]]=None
    goal_category: str
    target_value: float
    unit: Optional[str]=None
    deadline_dt: Optional[Any]=None
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True


class Users(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None


class ReadUsers(BaseModel):
    email: str
    password: str
    created_at_dt: Optional[Any]=None
    class Config:
        from_attributes = True




class PutActivitiesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    activity_type: str = Field(..., max_length=50)
    duration_minutes: Union[int, float] = Field(...)
    calories_burned: Optional[Union[int, float]]=None
    intensity: Optional[str]=None
    notes: Optional[str]=None
    logged_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutHealthMetricsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    metric_type: str = Field(..., max_length=50)
    value: Any = Field(...)
    unit: Optional[str]=None
    recorded_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostFoodLibrary(BaseModel):
    name: str = Field(..., max_length=255)
    brand: Optional[str]=None
    serving_size: Optional[str]=None
    calories_per_serving: Optional[Union[int, float]]=None
    protein_g: Optional[Any]=None
    carbs_g: Optional[Any]=None
    fats_g: Optional[Any]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutFoodLibraryId(BaseModel):
    id: str = Field(..., max_length=100)
    name: str = Field(..., max_length=255)
    brand: Optional[str]=None
    serving_size: Optional[str]=None
    calories_per_serving: Optional[Union[int, float]]=None
    protein_g: Optional[Any]=None
    carbs_g: Optional[Any]=None
    fats_g: Optional[Any]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostProfiles(BaseModel):
    user_id: Optional[Union[int, float]]=None
    name: str = Field(..., max_length=100)
    date_of_birth: Optional[str]=None
    gender: Optional[str]=None
    height_cm: Optional[Union[int, float]]=None
    weight_kg: Optional[Any]=None
    activity_level: Optional[str]=None
    goal_type: Optional[str]=None
    daily_calorie_target: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostNutritionLogs(BaseModel):
    user_id: Optional[Union[int, float]]=None
    meal_type: str = Field(..., max_length=50)
    food_name: str = Field(..., max_length=100)
    calories: Union[int, float] = Field(...)
    protein_g: Optional[Any]=None
    carbs_g: Optional[Any]=None
    fats_g: Optional[Any]=None
    serving_size: Optional[str]=None
    logged_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostActivities(BaseModel):
    user_id: Optional[Union[int, float]]=None
    activity_type: str = Field(..., max_length=50)
    duration_minutes: Union[int, float] = Field(...)
    calories_burned: Optional[Union[int, float]]=None
    intensity: Optional[str]=None
    notes: Optional[str]=None
    logged_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutNutritionLogsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    meal_type: str = Field(..., max_length=50)
    food_name: str = Field(..., max_length=100)
    calories: Union[int, float] = Field(...)
    protein_g: Optional[Any]=None
    carbs_g: Optional[Any]=None
    fats_g: Optional[Any]=None
    serving_size: Optional[str]=None
    logged_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostHealthMetrics(BaseModel):
    user_id: Optional[Union[int, float]]=None
    metric_type: str = Field(..., max_length=50)
    value: Any = Field(...)
    unit: Optional[str]=None
    recorded_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutProfilesId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    name: str = Field(..., max_length=100)
    date_of_birth: Optional[str]=None
    gender: Optional[str]=None
    height_cm: Optional[Union[int, float]]=None
    weight_kg: Optional[Any]=None
    activity_level: Optional[str]=None
    goal_type: Optional[str]=None
    daily_calorie_target: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None
    updated_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserAchievements(BaseModel):
    user_id: Optional[Union[int, float]]=None
    badge_name: str = Field(..., max_length=100)
    badge_description: Optional[str]=None
    earned_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserAchievementsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    badge_name: str = Field(..., max_length=100)
    badge_description: Optional[str]=None
    earned_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUsers(BaseModel):
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUsersId(BaseModel):
    id: str = Field(..., max_length=100)
    email: str = Field(..., max_length=255)
    password: str = Field(..., max_length=255)
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostUserGoals(BaseModel):
    user_id: Optional[Union[int, float]]=None
    goal_category: str = Field(..., max_length=50)
    target_value: Any = Field(...)
    unit: Optional[str]=None
    deadline_dt: Optional[str]=None
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PutUserGoalsId(BaseModel):
    id: str = Field(..., max_length=100)
    user_id: Optional[Union[int, float]]=None
    goal_category: str = Field(..., max_length=50)
    target_value: Any = Field(...)
    unit: Optional[str]=None
    deadline_dt: Optional[str]=None
    is_active: Optional[Union[int, float]]=None
    created_at_dt: Optional[str]=None

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserRegister(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



class PostPlatformAuthPackageMaysonAuthUserLogin(BaseModel):
    email: str = Field(..., max_length=100)
    password: str = Field(..., max_length=100)

    class Config:
        from_attributes = True



# Query Parameter Validation Schemas

class DeleteNutritionLogsIdQueryParams(BaseModel):
    """Query parameter validation for delete_nutrition_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteHealthMetricsIdQueryParams(BaseModel):
    """Query parameter validation for delete_health_metrics_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteActivitiesIdQueryParams(BaseModel):
    """Query parameter validation for delete_activities_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetFoodLibraryIdQueryParams(BaseModel):
    """Query parameter validation for get_food_library_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetProfilesIdQueryParams(BaseModel):
    """Query parameter validation for get_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetNutritionLogsIdQueryParams(BaseModel):
    """Query parameter validation for get_nutrition_logs_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetActivitiesIdQueryParams(BaseModel):
    """Query parameter validation for get_activities_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetHealthMetricsIdQueryParams(BaseModel):
    """Query parameter validation for get_health_metrics_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteFoodLibraryIdQueryParams(BaseModel):
    """Query parameter validation for delete_food_library_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteProfilesIdQueryParams(BaseModel):
    """Query parameter validation for delete_profiles_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserAchievementsIdQueryParams(BaseModel):
    """Query parameter validation for get_user_achievements_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserAchievementsIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_achievements_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUsersIdQueryParams(BaseModel):
    """Query parameter validation for get_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUsersIdQueryParams(BaseModel):
    """Query parameter validation for delete_users_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class GetUserGoalsIdQueryParams(BaseModel):
    """Query parameter validation for get_user_goals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True


class DeleteUserGoalsIdQueryParams(BaseModel):
    """Query parameter validation for delete_user_goals_id"""
    id: int = Field(..., ge=1, description="Id")

    class Config:
        populate_by_name = True
