from sqlalchemy.orm import Session, aliased
from database import SessionLocal
from sqlalchemy import and_, or_
from typing import *
from loguru import logger
from fastapi import Request, UploadFile, HTTPException, status
from fastapi.responses import RedirectResponse, StreamingResponse
import models, schemas
import boto3
import jwt
from datetime import datetime, timezone, date, time
import requests
import math
import os
import json
import random
import asyncio
from pathlib import Path
from dotenv import load_dotenv
from agents import (
    Agent,
    Runner,
    RunConfig,
    ModelSettings,
    InputGuardrail,
    OutputGuardrail,
)
import agent_session_store as store


load_dotenv()


def convert_to_datetime(date_string):
    if date_string is None:
        return datetime.now()
    if not date_string.strip():
        return datetime.now()
    if "T" in date_string:
        try:
            return datetime.fromisoformat(date_string.replace("Z", "+00:00"))
        except ValueError:
            date_part = date_string.split("T")[0]
            try:
                return datetime.strptime(date_part, "%Y-%m-%d")
            except ValueError:
                return datetime.now()
    else:
        # Try to determine format based on first segment
        parts = date_string.split("-")
        if len(parts[0]) == 4:
            # Likely YYYY-MM-DD format
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        # Try DD-MM-YYYY format
        try:
            return datetime.strptime(date_string, "%d-%m-%Y")
        except ValueError:
            return datetime.now()

        # Fallback: try YYYY-MM-DD if not already tried
        if len(parts[0]) != 4:
            try:
                return datetime.strptime(date_string, "%Y-%m-%d")
            except ValueError:
                return datetime.now()

        return datetime.now()


class SessionStoreAdapter:

    def load_session(self, session_id: str) -> dict:
        return store.load_session_memory(session_id)

    def save_session(self, session_id: str, data: dict) -> None:
        store.save_session_memory(session_id, data)


_memory_adapter = SessionStoreAdapter()


async def agent_create_session(body: str):
    """Start a new chat session."""
    meta = store.create_session(title=body, session_id=body)
    return meta


async def agent_get_history(session_id: str):
    """Return the human-readable message history for a session."""
    if not store.get_session(session_id):
        raise HTTPException(404, "Session not found")
    messages = store.get_chat_history(session_id)
    return {"session_id": session_id, "messages": messages}


async def _agent_generate_title(
    first_message: str, run_config: RunConfig, agent: Agent
) -> str:
    """Ask the LLM for a short 4-word session title from the first user message."""
    try:
        result = await asyncio.wait_for(
            Runner.run(
                agent,
                f"Give a 4-word title (no quotes, no punctuation) that summarises this message: {first_message[:300]}",
                run_config=run_config,
            ),
            timeout=15,
        )
        title = str(result.final_output).strip()[:60]
        return title if title else first_message[:40]
    except Exception:
        return first_message[:40]


async def put_activities_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutActivitiesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    activity_type: str = raw_data.activity_type
    duration_minutes: Union[int, float] = raw_data.duration_minutes
    calories_burned: Union[int, float] = raw_data.calories_burned
    intensity: str = raw_data.intensity
    notes: str = raw_data.notes
    logged_at_dt: str = convert_to_datetime(raw_data.logged_at_dt)

    query = db.query(models.Activities)
    query = query.filter(and_(models.Activities.id == id))
    activities_edited_record = query.first()

    if activities_edited_record:
        for key, value in {
            "id": id,
            "notes": notes,
            "user_id": user_id,
            "intensity": intensity,
            "logged_at_dt": logged_at_dt,
            "activity_type": activity_type,
            "calories_burned": calories_burned,
            "duration_minutes": duration_minutes,
        }.items():
            setattr(activities_edited_record, key, value)

        db.commit()

        db.refresh(activities_edited_record)

        activities_edited_record = (
            activities_edited_record.to_dict()
            if hasattr(activities_edited_record, "to_dict")
            else vars(activities_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"activities_edited_record": activities_edited_record},
    }
    return res


async def delete_nutrition_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.NutritionLogs)
    query = query.filter(and_(models.NutritionLogs.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        nutrition_logs_deleted = record_to_delete.to_dict()
    else:
        nutrition_logs_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"nutrition_logs_deleted": nutrition_logs_deleted},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_login_google(
    request: Request,
    db: Session,
):

    # define client

    try:
        import httpx

        async def google_login():
            async with httpx.AsyncClient() as client:
                headers = {
                    "Authorization": "Bearer v4.public.eyJlbWFpbF9pZCI6ICJzaGl2YW0uc3JpdmFzdGF2YSswMDAwMDAwMDAwMDAwMDAwMDAwMDAwMDAxQG5vdm9zdGFjay5jb20iLCAidXNlcl9pZCI6ICJjY2FiYjM3Mjk0NDY0ZWUyOGFjYzdlODIyNjZlYjRmZiIsICJvcmdfaWQiOiAiTkEiLCAic3RhdGUiOiAic2lnbnVwIiwgInJvbGVfbmFtZSI6ICJOQSIsICJyb2xlX2lkIjogIk5BIiwgInBsYW5faWQiOiAiMTAxIiwgImFjY291bnRfdmVyaWZpZWQiOiAiMSIsICJhY2NvdW50X3N0YXR1cyI6ICIwIiwgInVzZXJfbmFtZSI6ICJzaGl2YW0xMjM0NTY3ODkiLCAic2lnbnVwX3F1ZXN0aW9uIjogMywgInRva2VuX2xpbWl0IjogbnVsbCwgInRva2VuX3R5cGUiOiAiYWNjZXNzIiwgImV4cCI6IDE3ODEwMDI2NTgsICJleHBpcnlfdGltZSI6IDE3ODEwMDI2NTh9IkRNvweDCzy2AccDzeGxejjee_JY74VZ2J2k8-Nyar8OmxSqZMN08FlxsNKnocST6PpOmgnISnf6FOF2JfP7BA",
                    "Content-Type": "application/json",
                }

                res = await client.get(
                    "https://api-release.beemerbenzbentley.site/sigma/api/v1/sso/auth/google/login?collection_id=coll_5520a1a4ff1d4307bb56bf092140291e",
                    headers=headers,
                )

            res.raise_for_status()

            try:
                response_obj = dict(res.json())
                final_url = response_obj.get("value")
                return final_url
            except Exception as e:
                return f"https://mayson.dev/not-found?reason={str(e)}"

        return RedirectResponse(url=await google_login())
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def put_health_metrics_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutHealthMetricsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    metric_type: str = raw_data.metric_type
    value: float = raw_data.value
    unit: str = raw_data.unit
    recorded_at_dt: str = convert_to_datetime(raw_data.recorded_at_dt)

    query = db.query(models.HealthMetrics)
    query = query.filter(and_(models.HealthMetrics.id == id))
    health_metrics_edited_record = query.first()

    if health_metrics_edited_record:
        for key, value in {
            "id": id,
            "unit": unit,
            "value": value,
            "user_id": user_id,
            "metric_type": metric_type,
            "recorded_at_dt": recorded_at_dt,
        }.items():
            setattr(health_metrics_edited_record, key, value)

        db.commit()

        db.refresh(health_metrics_edited_record)

        health_metrics_edited_record = (
            health_metrics_edited_record.to_dict()
            if hasattr(health_metrics_edited_record, "to_dict")
            else vars(health_metrics_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"health_metrics_edited_record": health_metrics_edited_record},
    }
    return res


async def delete_health_metrics_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.HealthMetrics)
    query = query.filter(and_(models.HealthMetrics.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        health_metrics_deleted = record_to_delete.to_dict()
    else:
        health_metrics_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"health_metrics_deleted": health_metrics_deleted},
    }
    return res


async def delete_activities_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Activities)
    query = query.filter(and_(models.Activities.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        activities_deleted = record_to_delete.to_dict()
    else:
        activities_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"activities_deleted": activities_deleted},
    }
    return res


async def get_food_library(
    request: Request,
    db: Session,
):

    query = db.query(models.FoodLibrary)

    food_library_all = query.all()
    food_library_all = (
        [new_data.to_dict() for new_data in food_library_all]
        if food_library_all
        else food_library_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"food_library_all": food_library_all},
    }
    return res


async def get_food_library_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FoodLibrary)
    query = query.filter(and_(models.FoodLibrary.id == id))

    food_library_one = query.first()

    food_library_one = (
        (
            food_library_one.to_dict()
            if hasattr(food_library_one, "to_dict")
            else vars(food_library_one)
        )
        if food_library_one
        else food_library_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"food_library_one": food_library_one},
    }
    return res


async def post_food_library(
    request: Request,
    db: Session,
    raw_data: schemas.PostFoodLibrary,
):
    name: str = raw_data.name
    brand: str = raw_data.brand
    serving_size: str = raw_data.serving_size
    calories_per_serving: Union[int, float] = raw_data.calories_per_serving
    protein_g: float = raw_data.protein_g
    carbs_g: float = raw_data.carbs_g
    fats_g: float = raw_data.fats_g
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "name": name,
        "brand": brand,
        "fats_g": fats_g,
        "carbs_g": carbs_g,
        "protein_g": protein_g,
        "serving_size": serving_size,
        "created_at_dt": created_at_dt,
        "calories_per_serving": calories_per_serving,
    }
    new_food_library = models.FoodLibrary(**record_to_be_added)
    db.add(new_food_library)
    db.commit()
    db.refresh(new_food_library)
    food_library_inserted_record = new_food_library.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"food_library_inserted_record": food_library_inserted_record},
    }
    return res


async def put_food_library_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutFoodLibraryId,
):
    id: str = raw_data.id
    name: str = raw_data.name
    brand: str = raw_data.brand
    serving_size: str = raw_data.serving_size
    calories_per_serving: Union[int, float] = raw_data.calories_per_serving
    protein_g: float = raw_data.protein_g
    carbs_g: float = raw_data.carbs_g
    fats_g: float = raw_data.fats_g
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.FoodLibrary)
    query = query.filter(and_(models.FoodLibrary.id == id))
    food_library_edited_record = query.first()

    if food_library_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "brand": brand,
            "fats_g": fats_g,
            "carbs_g": carbs_g,
            "protein_g": protein_g,
            "serving_size": serving_size,
            "created_at_dt": created_at_dt,
            "calories_per_serving": calories_per_serving,
        }.items():
            setattr(food_library_edited_record, key, value)

        db.commit()

        db.refresh(food_library_edited_record)

        food_library_edited_record = (
            food_library_edited_record.to_dict()
            if hasattr(food_library_edited_record, "to_dict")
            else vars(food_library_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"food_library_edited_record": food_library_edited_record},
    }
    return res


async def get_activities(
    request: Request,
    db: Session,
):

    query = db.query(models.Activities)

    activities_all = query.all()
    activities_all = (
        [new_data.to_dict() for new_data in activities_all]
        if activities_all
        else activities_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"activities_all": activities_all},
    }
    return res


async def get_nutrition_logs(
    request: Request,
    db: Session,
):

    query = db.query(models.NutritionLogs)

    nutrition_logs_all = query.all()
    nutrition_logs_all = (
        [new_data.to_dict() for new_data in nutrition_logs_all]
        if nutrition_logs_all
        else nutrition_logs_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"nutrition_logs_all": nutrition_logs_all},
    }
    return res


async def get_profiles(
    request: Request,
    db: Session,
):

    query = db.query(models.Profiles)

    profiles_all = query.all()
    profiles_all = (
        [new_data.to_dict() for new_data in profiles_all]
        if profiles_all
        else profiles_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_all": profiles_all},
    }
    return res


async def get_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    profiles_one = query.first()

    profiles_one = (
        (
            profiles_one.to_dict()
            if hasattr(profiles_one, "to_dict")
            else vars(profiles_one)
        )
        if profiles_one
        else profiles_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_one": profiles_one},
    }
    return res


async def post_profiles(
    request: Request,
    db: Session,
    raw_data: schemas.PostProfiles,
):
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    date_of_birth: str = raw_data.date_of_birth
    gender: str = raw_data.gender
    height_cm: Union[int, float] = raw_data.height_cm
    weight_kg: float = raw_data.weight_kg
    activity_level: str = raw_data.activity_level
    goal_type: str = raw_data.goal_type
    daily_calorie_target: Union[int, float] = raw_data.daily_calorie_target
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    record_to_be_added = {
        "name": name,
        "gender": gender,
        "user_id": user_id,
        "goal_type": goal_type,
        "height_cm": height_cm,
        "weight_kg": weight_kg,
        "created_at_dt": created_at_dt,
        "date_of_birth": date_of_birth,
        "updated_at_dt": updated_at_dt,
        "activity_level": activity_level,
        "daily_calorie_target": daily_calorie_target,
    }
    new_profiles = models.Profiles(**record_to_be_added)
    db.add(new_profiles)
    db.commit()
    db.refresh(new_profiles)
    profiles_inserted_record = new_profiles.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_inserted_record": profiles_inserted_record},
    }
    return res


async def get_user_achievements(
    request: Request,
    db: Session,
):

    query = db.query(models.UserAchievements)

    user_achievements_all = query.all()
    user_achievements_all = (
        [new_data.to_dict() for new_data in user_achievements_all]
        if user_achievements_all
        else user_achievements_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_achievements_all": user_achievements_all},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_callback(
    request: Request,
    db: Session,
):

    user_identity: str = "i"

    user_password: str = "top_secret_area_51"

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(user_password)

    # get user email from request

    try:
        param_obj = dict(request.query_params)

        not_found_page = "https://mayson.dev/not-found"
        user_identity = param_obj.get(
            "user_email", "no-user-identity-received-from-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))
    has_a_record = query.count() > 0

    if has_a_record:
        pass

    else:

        record_to_be_added = {"email": user_identity, "password": encrypt_pass}
        new_users = models.Users(**record_to_be_added)
        db.add(new_users)
        db.commit()
        db.refresh(new_users)
        post_user_record = new_users.to_dict()

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == user_identity))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """ZG7x9BCCaRtrVB0xuUVFsKVu2Fi2mrMlQLgOd3UX9vc="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    # define client

    try:
        request_token = generated_jwt or "no-generated-jwt"
        request_provider = param_obj.get("provider", "no-provider-from-backend")
        final_url = f'{param_obj.get("frontend-redirect", not_found_page)}?token={request_token}&provider={request_provider}'

        return RedirectResponse(url=final_url)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"message": "success_response"},
    }
    return res


async def get_nutrition_logs_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.NutritionLogs)
    query = query.filter(and_(models.NutritionLogs.id == id))

    nutrition_logs_one = query.first()

    nutrition_logs_one = (
        (
            nutrition_logs_one.to_dict()
            if hasattr(nutrition_logs_one, "to_dict")
            else vars(nutrition_logs_one)
        )
        if nutrition_logs_one
        else nutrition_logs_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"nutrition_logs_one": nutrition_logs_one},
    }
    return res


async def get_activities_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Activities)
    query = query.filter(and_(models.Activities.id == id))

    activities_one = query.first()

    activities_one = (
        (
            activities_one.to_dict()
            if hasattr(activities_one, "to_dict")
            else vars(activities_one)
        )
        if activities_one
        else activities_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"activities_one": activities_one},
    }
    return res


async def post_nutrition_logs(
    request: Request,
    db: Session,
    raw_data: schemas.PostNutritionLogs,
):
    user_id: Union[int, float] = raw_data.user_id
    meal_type: str = raw_data.meal_type
    food_name: str = raw_data.food_name
    calories: Union[int, float] = raw_data.calories
    protein_g: float = raw_data.protein_g
    carbs_g: float = raw_data.carbs_g
    fats_g: float = raw_data.fats_g
    serving_size: str = raw_data.serving_size
    logged_at_dt: str = convert_to_datetime(raw_data.logged_at_dt)

    record_to_be_added = {
        "fats_g": fats_g,
        "carbs_g": carbs_g,
        "user_id": user_id,
        "calories": calories,
        "food_name": food_name,
        "meal_type": meal_type,
        "protein_g": protein_g,
        "logged_at_dt": logged_at_dt,
        "serving_size": serving_size,
    }
    new_nutrition_logs = models.NutritionLogs(**record_to_be_added)
    db.add(new_nutrition_logs)
    db.commit()
    db.refresh(new_nutrition_logs)
    nutrition_logs_inserted_record = new_nutrition_logs.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"nutrition_logs_inserted_record": nutrition_logs_inserted_record},
    }
    return res


async def get_health_metrics(
    request: Request,
    db: Session,
):

    query = db.query(models.HealthMetrics)

    health_metrics_all = query.all()
    health_metrics_all = (
        [new_data.to_dict() for new_data in health_metrics_all]
        if health_metrics_all
        else health_metrics_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"health_metrics_all": health_metrics_all},
    }
    return res


async def get_health_metrics_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.HealthMetrics)
    query = query.filter(and_(models.HealthMetrics.id == id))

    health_metrics_one = query.first()

    health_metrics_one = (
        (
            health_metrics_one.to_dict()
            if hasattr(health_metrics_one, "to_dict")
            else vars(health_metrics_one)
        )
        if health_metrics_one
        else health_metrics_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"health_metrics_one": health_metrics_one},
    }
    return res


async def post_activities(
    request: Request,
    db: Session,
    raw_data: schemas.PostActivities,
):
    user_id: Union[int, float] = raw_data.user_id
    activity_type: str = raw_data.activity_type
    duration_minutes: Union[int, float] = raw_data.duration_minutes
    calories_burned: Union[int, float] = raw_data.calories_burned
    intensity: str = raw_data.intensity
    notes: str = raw_data.notes
    logged_at_dt: str = convert_to_datetime(raw_data.logged_at_dt)

    record_to_be_added = {
        "notes": notes,
        "user_id": user_id,
        "intensity": intensity,
        "logged_at_dt": logged_at_dt,
        "activity_type": activity_type,
        "calories_burned": calories_burned,
        "duration_minutes": duration_minutes,
    }
    new_activities = models.Activities(**record_to_be_added)
    db.add(new_activities)
    db.commit()
    db.refresh(new_activities)
    activities_inserted_record = new_activities.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"activities_inserted_record": activities_inserted_record},
    }
    return res


async def put_nutrition_logs_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutNutritionLogsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    meal_type: str = raw_data.meal_type
    food_name: str = raw_data.food_name
    calories: Union[int, float] = raw_data.calories
    protein_g: float = raw_data.protein_g
    carbs_g: float = raw_data.carbs_g
    fats_g: float = raw_data.fats_g
    serving_size: str = raw_data.serving_size
    logged_at_dt: str = convert_to_datetime(raw_data.logged_at_dt)

    query = db.query(models.NutritionLogs)
    query = query.filter(and_(models.NutritionLogs.id == id))
    nutrition_logs_edited_record = query.first()

    if nutrition_logs_edited_record:
        for key, value in {
            "id": id,
            "fats_g": fats_g,
            "carbs_g": carbs_g,
            "user_id": user_id,
            "calories": calories,
            "food_name": food_name,
            "meal_type": meal_type,
            "protein_g": protein_g,
            "logged_at_dt": logged_at_dt,
            "serving_size": serving_size,
        }.items():
            setattr(nutrition_logs_edited_record, key, value)

        db.commit()

        db.refresh(nutrition_logs_edited_record)

        nutrition_logs_edited_record = (
            nutrition_logs_edited_record.to_dict()
            if hasattr(nutrition_logs_edited_record, "to_dict")
            else vars(nutrition_logs_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"nutrition_logs_edited_record": nutrition_logs_edited_record},
    }
    return res


async def delete_food_library_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.FoodLibrary)
    query = query.filter(and_(models.FoodLibrary.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        food_library_deleted = record_to_delete.to_dict()
    else:
        food_library_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"food_library_deleted": food_library_deleted},
    }
    return res


async def post_health_metrics(
    request: Request,
    db: Session,
    raw_data: schemas.PostHealthMetrics,
):
    user_id: Union[int, float] = raw_data.user_id
    metric_type: str = raw_data.metric_type
    value: float = raw_data.value
    unit: str = raw_data.unit
    recorded_at_dt: str = convert_to_datetime(raw_data.recorded_at_dt)

    record_to_be_added = {
        "unit": unit,
        "value": value,
        "user_id": user_id,
        "metric_type": metric_type,
        "recorded_at_dt": recorded_at_dt,
    }
    new_health_metrics = models.HealthMetrics(**record_to_be_added)
    db.add(new_health_metrics)
    db.commit()
    db.refresh(new_health_metrics)
    health_metrics_inserted_record = new_health_metrics.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"health_metrics_inserted_record": health_metrics_inserted_record},
    }
    return res


async def put_profiles_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutProfilesId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    name: str = raw_data.name
    date_of_birth: str = raw_data.date_of_birth
    gender: str = raw_data.gender
    height_cm: Union[int, float] = raw_data.height_cm
    weight_kg: float = raw_data.weight_kg
    activity_level: str = raw_data.activity_level
    goal_type: str = raw_data.goal_type
    daily_calorie_target: Union[int, float] = raw_data.daily_calorie_target
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)
    updated_at_dt: str = convert_to_datetime(raw_data.updated_at_dt)

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))
    profiles_edited_record = query.first()

    if profiles_edited_record:
        for key, value in {
            "id": id,
            "name": name,
            "gender": gender,
            "user_id": user_id,
            "goal_type": goal_type,
            "height_cm": height_cm,
            "weight_kg": weight_kg,
            "created_at_dt": created_at_dt,
            "date_of_birth": date_of_birth,
            "updated_at_dt": updated_at_dt,
            "activity_level": activity_level,
            "daily_calorie_target": daily_calorie_target,
        }.items():
            setattr(profiles_edited_record, key, value)

        db.commit()

        db.refresh(profiles_edited_record)

        profiles_edited_record = (
            profiles_edited_record.to_dict()
            if hasattr(profiles_edited_record, "to_dict")
            else vars(profiles_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_edited_record": profiles_edited_record},
    }
    return res


async def delete_profiles_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Profiles)
    query = query.filter(and_(models.Profiles.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        profiles_deleted = record_to_delete.to_dict()
    else:
        profiles_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"profiles_deleted": profiles_deleted},
    }
    return res


async def get_user_achievements_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserAchievements)
    query = query.filter(and_(models.UserAchievements.id == id))

    user_achievements_one = query.first()

    user_achievements_one = (
        (
            user_achievements_one.to_dict()
            if hasattr(user_achievements_one, "to_dict")
            else vars(user_achievements_one)
        )
        if user_achievements_one
        else user_achievements_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_achievements_one": user_achievements_one},
    }
    return res


async def post_user_achievements(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserAchievements,
):
    user_id: Union[int, float] = raw_data.user_id
    badge_name: str = raw_data.badge_name
    badge_description: str = raw_data.badge_description
    earned_at_dt: str = convert_to_datetime(raw_data.earned_at_dt)

    record_to_be_added = {
        "user_id": user_id,
        "badge_name": badge_name,
        "earned_at_dt": earned_at_dt,
        "badge_description": badge_description,
    }
    new_user_achievements = models.UserAchievements(**record_to_be_added)
    db.add(new_user_achievements)
    db.commit()
    db.refresh(new_user_achievements)
    user_achievements_inserted_record = new_user_achievements.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {
            "user_achievements_inserted_record": user_achievements_inserted_record
        },
    }
    return res


async def put_user_achievements_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserAchievementsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    badge_name: str = raw_data.badge_name
    badge_description: str = raw_data.badge_description
    earned_at_dt: str = convert_to_datetime(raw_data.earned_at_dt)

    query = db.query(models.UserAchievements)
    query = query.filter(and_(models.UserAchievements.id == id))
    user_achievements_edited_record = query.first()

    if user_achievements_edited_record:
        for key, value in {
            "id": id,
            "user_id": user_id,
            "badge_name": badge_name,
            "earned_at_dt": earned_at_dt,
            "badge_description": badge_description,
        }.items():
            setattr(user_achievements_edited_record, key, value)

        db.commit()

        db.refresh(user_achievements_edited_record)

        user_achievements_edited_record = (
            user_achievements_edited_record.to_dict()
            if hasattr(user_achievements_edited_record, "to_dict")
            else vars(user_achievements_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_achievements_edited_record": user_achievements_edited_record},
    }
    return res


async def delete_user_achievements_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserAchievements)
    query = query.filter(and_(models.UserAchievements.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_achievements_deleted = record_to_delete.to_dict()
    else:
        user_achievements_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_achievements_deleted": user_achievements_deleted},
    }
    return res


async def get_users(
    request: Request,
    db: Session,
):

    query = db.query(models.Users)

    users_all = query.all()
    users_all = (
        [new_data.to_dict() for new_data in users_all] if users_all else users_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_all": users_all},
    }
    return res


async def get_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    users_one = query.first()

    users_one = (
        (users_one.to_dict() if hasattr(users_one, "to_dict") else vars(users_one))
        if users_one
        else users_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_one": users_one},
    }
    return res


async def post_users(
    request: Request,
    db: Session,
    raw_data: schemas.PostUsers,
):
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "email": email,
        "password": password,
        "created_at_dt": created_at_dt,
    }
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    users_inserted_record = new_users.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_inserted_record": users_inserted_record},
    }
    return res


async def put_users_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUsersId,
):
    id: str = raw_data.id
    email: str = raw_data.email
    password: str = raw_data.password
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))
    users_edited_record = query.first()

    if users_edited_record:
        for key, value in {
            "id": id,
            "email": email,
            "password": password,
            "created_at_dt": created_at_dt,
        }.items():
            setattr(users_edited_record, key, value)

        db.commit()

        db.refresh(users_edited_record)

        users_edited_record = (
            users_edited_record.to_dict()
            if hasattr(users_edited_record, "to_dict")
            else vars(users_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_edited_record": users_edited_record},
    }
    return res


async def delete_users_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        users_deleted = record_to_delete.to_dict()
    else:
        users_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"users_deleted": users_deleted},
    }
    return res


async def get_user_goals(
    request: Request,
    db: Session,
):

    query = db.query(models.UserGoals)

    user_goals_all = query.all()
    user_goals_all = (
        [new_data.to_dict() for new_data in user_goals_all]
        if user_goals_all
        else user_goals_all
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_goals_all": user_goals_all},
    }
    return res


async def get_user_goals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserGoals)
    query = query.filter(and_(models.UserGoals.id == id))

    user_goals_one = query.first()

    user_goals_one = (
        (
            user_goals_one.to_dict()
            if hasattr(user_goals_one, "to_dict")
            else vars(user_goals_one)
        )
        if user_goals_one
        else user_goals_one
    )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_goals_one": user_goals_one},
    }
    return res


async def post_user_goals(
    request: Request,
    db: Session,
    raw_data: schemas.PostUserGoals,
):
    user_id: Union[int, float] = raw_data.user_id
    goal_category: str = raw_data.goal_category
    target_value: float = raw_data.target_value
    unit: str = raw_data.unit
    deadline_dt: str = convert_to_datetime(raw_data.deadline_dt)
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    record_to_be_added = {
        "unit": unit,
        "user_id": user_id,
        "is_active": is_active,
        "deadline_dt": deadline_dt,
        "target_value": target_value,
        "created_at_dt": created_at_dt,
        "goal_category": goal_category,
    }
    new_user_goals = models.UserGoals(**record_to_be_added)
    db.add(new_user_goals)
    db.commit()
    db.refresh(new_user_goals)
    user_goals_inserted_record = new_user_goals.to_dict()

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_goals_inserted_record": user_goals_inserted_record},
    }
    return res


async def put_user_goals_id(
    request: Request,
    db: Session,
    raw_data: schemas.PutUserGoalsId,
):
    id: str = raw_data.id
    user_id: Union[int, float] = raw_data.user_id
    goal_category: str = raw_data.goal_category
    target_value: float = raw_data.target_value
    unit: str = raw_data.unit
    deadline_dt: str = convert_to_datetime(raw_data.deadline_dt)
    is_active: Union[int, float] = raw_data.is_active
    created_at_dt: str = convert_to_datetime(raw_data.created_at_dt)

    query = db.query(models.UserGoals)
    query = query.filter(and_(models.UserGoals.id == id))
    user_goals_edited_record = query.first()

    if user_goals_edited_record:
        for key, value in {
            "id": id,
            "unit": unit,
            "user_id": user_id,
            "is_active": is_active,
            "deadline_dt": deadline_dt,
            "target_value": target_value,
            "created_at_dt": created_at_dt,
            "goal_category": goal_category,
        }.items():
            setattr(user_goals_edited_record, key, value)

        db.commit()

        db.refresh(user_goals_edited_record)

        user_goals_edited_record = (
            user_goals_edited_record.to_dict()
            if hasattr(user_goals_edited_record, "to_dict")
            else vars(user_goals_edited_record)
        )

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_goals_edited_record": user_goals_edited_record},
    }
    return res


async def delete_user_goals_id(
    request: Request,
    db: Session,
    id: Union[int, float],
):

    query = db.query(models.UserGoals)
    query = query.filter(and_(models.UserGoals.id == id))

    record_to_delete = query.first()
    if record_to_delete:
        db.delete(record_to_delete)
        db.commit()
        user_goals_deleted = record_to_delete.to_dict()
    else:
        user_goals_deleted = record_to_delete

    res = {
        "status": 200,
        "message": "This is the default message.",
        "data": {"user_goals_deleted": user_goals_deleted},
    }
    return res


async def post_platform_auth_package_mayson_auth_user_register(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserRegister,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    existing_record = query.first()

    existing_record = (
        (
            existing_record.to_dict()
            if hasattr(existing_record, "to_dict")
            else vars(existing_record)
        )
        if existing_record
        else existing_record
    )

    if existing_record:

        raise HTTPException(status_code=400, detail="User already exists.")
    else:
        pass

    from passlib.hash import md5_crypt

    encrypt_pass = md5_crypt.hash(password)

    record_to_be_added = {"email": email, "password": encrypt_pass}
    new_users = models.Users(**record_to_be_added)
    db.add(new_users)
    db.commit()
    db.refresh(new_users)
    post_user_record = new_users.to_dict()

    res = {"status": 200, "message": "User registered successfully", "data": {}}
    return res


async def post_platform_auth_package_mayson_auth_user_login(
    request: Request,
    db: Session,
    raw_data: schemas.PostPlatformAuthPackageMaysonAuthUserLogin,
):
    email: str = raw_data.email
    password: str = raw_data.password

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    oneRecord = query.first()

    oneRecord = (
        (oneRecord.to_dict() if hasattr(oneRecord, "to_dict") else vars(oneRecord))
        if oneRecord
        else oneRecord
    )

    if oneRecord:
        from passlib.hash import md5_crypt

        password_hash_mayson = oneRecord["password"]
        password_valid = md5_crypt.verify(password, password_hash_mayson)
        if password_valid:
            validated_password = True
        else:
            validated_password = False
    else:
        validated_password = False

    login_status: str = "Login initiated"

    if validated_password:

        login_status = "Login success"

    else:

        raise HTTPException(status_code=401, detail="Bad credentials.")

    query = db.query(models.Users)
    query = query.filter(and_(models.Users.email == email))

    user_record = query.first()

    user_record = (
        (
            user_record.to_dict()
            if hasattr(user_record, "to_dict")
            else vars(user_record)
        )
        if user_record
        else user_record
    )

    import jwt
    from datetime import timezone

    secret_key = """ZG7x9BCCaRtrVB0xuUVFsKVu2Fi2mrMlQLgOd3UX9vc="""
    bs_jwt_payload = {
        "exp": int(datetime.now(timezone.utc).timestamp() + 86400),
        "data": user_record,
    }

    generated_jwt = jwt.encode(bs_jwt_payload, secret_key, algorithm="HS256")

    login_status = "Login successful"

    res = {
        "status": 200,
        "message": "Login successful",
        "data": {"jwt": generated_jwt, "login_status": login_status},
    }
    return res


async def get_platform_auth_package_mayson_sso_auth_me(
    request: Request,
    db: Session,
):

    # get auth header

    try:
        auth_header = request.headers.get("authorization")
        auth_header = (
            auth_header[7:]
            if auth_header and auth_header.lower().startswith("bearer ")
            else auth_header
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    import jwt

    try:
        user_profile = jwt.decode(
            auth_header,
            """ZG7x9BCCaRtrVB0xuUVFsKVu2Fi2mrMlQLgOd3UX9vc=""",
            algorithms=["HS256"],
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token.")

    # profile_data = user_profile["data"]

    try:
        profile_data = user_profile["data"]
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

    res = {
        "status": 200,
        "message": "The request has been successfully processed",
        "data": {"user_profile": profile_data},
    }
    return res
