from rest_framework.permissions import AllowAny
from rest_framework.schemas import get_schema_view
from rest_framework.schemas.openapi import AutoSchema


class BlogAutoSchema(AutoSchema):
    def get_operation_id(self, path, method):
        method_name = method.lower()
        cleaned = [segment.strip("{}").replace("-", "_") for segment in path.split("/") if segment]
        return "_".join([method_name] + cleaned)

    def get_tags(self, path, method):
        del method
        parts = [segment for segment in path.split("/") if segment]
        if not parts:
            return ["default"]
        if parts[0] == "api" and len(parts) > 1:
            return [parts[1]]
        return [parts[0]]
schema_view = get_schema_view(
    title="Smart Blog API",
    description="智能技术博客平台后端接口文档",
    version="1.0.0",
    public=True,
    permission_classes=[AllowAny],
)
