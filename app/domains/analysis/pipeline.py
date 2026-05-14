from __future__ import annotations
import asyncio
import json
import time
import uuid
from typing import Any

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.domains.analysis.models import (
    AnalysisResult,
    BoundingBox,
    DetectedObject,
    DominantColor,
    EstimatedDimensions,
    FurnitureCategory,
    LightingCondition,
    MaterialTag,
    RoomAnalysis,
    RoomType,
    StyleTag,
)

settings = get_settings()

_VISION_SYSTEM = """
You are a professional interior design analyst with expertise in furniture recognition,
material identification, and style classification.

Analyze the provided room image and return a single JSON object matching this schema:
{
  "objects": [
    {
      "category": "<furniture category>",
      "label": "<specific description, e.g. 'oak three-seat sofa'>",
      "confidence": <0.0-1.0>,
      "bounding_box": {"x": <0-1>, "y": <0-1>, "width": <0-1>, "height": <0-1>},
      "style_tags": ["<style>", ...],
      "material_tags": ["<material>", ...],
      "colors": [{"hex": "#RRGGBB", "name": "<color name>", "weight": <0-1>}],
      "dimensions_cm": {"width_cm": <n>, "depth_cm": <n>, "height_cm": <n>} | null
    }
  ],
  "room": {
    "type": "<room type>",
    "lighting": "<lighting condition>",
    "dominant_style": "<style>",
    "dominant_style_confidence": <0-1>,
    "palette": [{"hex": "#RRGGBB", "name": "<name>", "weight": <0-1>}],
    "area_sqm_estimate": <number> | null,
    "style_breakdown": {"<style>": <probability>, ...}
  },
  "style_prompt": "<2-3 sentence interior design description for use as AI context>"
}

Be precise with bounding boxes (normalized 0..1 from top-left).
Only include objects with confidence >= 0.6.
""".strip()


class VisionPipeline:
    def __init__(self) -> None:
        self._client = AsyncOpenAI(api_key=settings.openai_api_key)

    async def run(
        self,
        image_url: str | None = None,
        image_base64: str | None = None,
        detect_dimensions: bool = False,
    ) -> AnalysisResult:
        started = time.monotonic()
        job_id = str(uuid.uuid4())

        raw = await self._call_vision(image_url, image_base64, detect_dimensions)
        result = self._build_result(job_id, image_url or "base64://image", raw)
        result = result.model_copy(update={"processing_ms": int((time.monotonic() - started) * 1000)})
        return result

    async def _call_vision(
        self,
        image_url: str | None,
        image_base64: str | None,
        detect_dimensions: bool,
    ) -> dict[str, Any]:
        if image_url:
            img_content: dict[str, Any] = {"type": "image_url", "image_url": {"url": image_url, "detail": "high"}}
        elif image_base64:
            img_content = {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}", "detail": "high"}}
        else:
            raise ValueError("No image source provided")

        extra = " Include estimated real-world dimensions." if detect_dimensions else ""
        response = await self._client.chat.completions.create(
            model=settings.openai_vision_model,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _VISION_SYSTEM + extra},
                {"role": "user", "content": [img_content, {"type": "text", "text": "Analyze this room."}]},
            ],
            max_tokens=4096,
        )
        return json.loads(response.choices[0].message.content)

    def _build_result(self, job_id: str, image_url: str, raw: dict[str, Any]) -> AnalysisResult:
        objects = [
            DetectedObject(
                id=str(uuid.uuid4()),
                category=self._safe_enum(FurnitureCategory, obj.get("category", "decor"), FurnitureCategory.DECOR),
                label=obj.get("label", ""),
                confidence=float(obj.get("confidence", 0.5)),
                bounding_box=BoundingBox(**obj["bounding_box"]),
                style_tags=[self._safe_enum(StyleTag, s, None) for s in obj.get("style_tags", []) if s in StyleTag._value2member_map_],  # type: ignore[misc]
                material_tags=[self._safe_enum(MaterialTag, m, None) for m in obj.get("material_tags", []) if m in MaterialTag._value2member_map_],  # type: ignore[misc]
                colors=[DominantColor(**c) for c in obj.get("colors", [])],
                dimensions=EstimatedDimensions(**obj["dimensions_cm"]) if obj.get("dimensions_cm") else None,
            )
            for obj in raw.get("objects", [])
            if float(obj.get("confidence", 0)) >= settings.analysis_confidence_threshold
        ]

        room_raw = raw.get("room", {})
        room = RoomAnalysis(
            type=self._safe_enum(RoomType, room_raw.get("type", "living_room"), RoomType.LIVING_ROOM),
            lighting=self._safe_enum(LightingCondition, room_raw.get("lighting", "natural_soft"), LightingCondition.NATURAL_SOFT),
            dominant_style=self._safe_enum(StyleTag, room_raw.get("dominant_style", "contemporary"), StyleTag.CONTEMPORARY),
            dominant_style_confidence=float(room_raw.get("dominant_style_confidence", 0.5)),
            palette=[DominantColor(**c) for c in room_raw.get("palette", [])],
            area_sqm_estimate=room_raw.get("area_sqm_estimate"),
            style_breakdown=room_raw.get("style_breakdown", {}),
        )

        return AnalysisResult(
            job_id=job_id,
            image_url=image_url,
            objects=objects,
            room=room,
            style_prompt=raw.get("style_prompt", ""),
            processing_ms=0,
            model=settings.openai_vision_model,
        )

    def _safe_enum(self, enum_cls: type, value: str, default: Any) -> Any:
        try:
            return enum_cls(value)
        except ValueError:
            return default


class VisionPipelineStub(VisionPipeline):
    async def _call_vision(self, *args: Any, **kwargs: Any) -> dict[str, Any]:
        await asyncio.sleep(0.05)
        return {
            "objects": [
                {
                    "category": "sofa",
                    "label": "3-seat linen sofa on oak legs",
                    "confidence": 0.97,
                    "bounding_box": {"x": 0.08, "y": 0.35, "width": 0.58, "height": 0.38},
                    "style_tags": ["scandinavian", "minimalist"],
                    "material_tags": ["fabric", "solid_wood"],
                    "colors": [{"hex": "#C9B99A", "name": "Warm Sand", "weight": 0.62}, {"hex": "#3D2B1F", "name": "Dark Walnut", "weight": 0.18}],
                    "dimensions_cm": {"width_cm": 220, "depth_cm": 90, "height_cm": 82},
                },
                {
                    "category": "coffee_table",
                    "label": "Oval marble-top coffee table",
                    "confidence": 0.91,
                    "bounding_box": {"x": 0.25, "y": 0.62, "width": 0.28, "height": 0.15},
                    "style_tags": ["contemporary", "minimalist"],
                    "material_tags": ["marble", "metal"],
                    "colors": [{"hex": "#E8E4DF", "name": "Ivory Stone", "weight": 0.75}],
                    "dimensions_cm": None,
                },
            ],
            "room": {
                "type": "living_room",
                "lighting": "natural_bright",
                "dominant_style": "scandinavian",
                "dominant_style_confidence": 0.88,
                "palette": [
                    {"hex": "#F4EFE6", "name": "Cream", "weight": 0.45},
                    {"hex": "#C9B99A", "name": "Warm Sand", "weight": 0.25},
                    {"hex": "#3D2B1F", "name": "Dark Walnut", "weight": 0.15},
                ],
                "area_sqm_estimate": 28.5,
                "style_breakdown": {"scandinavian": 0.88, "minimalist": 0.72, "japandi": 0.41},
            },
            "style_prompt": (
                "A bright Scandinavian living room with warm neutral tones and natural materials. "
                "Clean lines and honest craftsmanship define the space — linen-upholstered sofa on solid oak legs, "
                "a marble accent table catching afternoon light from large windows."
            ),
        }
