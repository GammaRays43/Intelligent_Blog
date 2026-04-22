from rest_framework import serializers


class SummarySerializer(serializers.Serializer):
    content = serializers.CharField()


class TranslationSerializer(serializers.Serializer):
    content = serializers.CharField()
    source_lang = serializers.CharField(default="auto", required=False)
    target_lang = serializers.CharField(default="zh", required=False)


class QARequestSerializer(serializers.Serializer):
    question = serializers.CharField()
    article_id = serializers.IntegerField(required=False)
    top_k = serializers.IntegerField(required=False, default=4, min_value=1, max_value=8)


class CommentModerationRequestSerializer(serializers.Serializer):
    content = serializers.CharField()
