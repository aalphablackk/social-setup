from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("ai_providers", "0004_merge_provider_preference"),
    ]

    operations = [
        migrations.AddField(
            model_name="aiusagerecord",
            name="usage_kind",
            field=models.CharField(choices=[("text", "Text generation"), ("image", "Image generation")], default="text", max_length=12),
        ),
        migrations.AddField(
            model_name="aiusagerecord",
            name="image_count",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="aiusagerecord",
            name="user_id_snapshot",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="aiusagerecord",
            name="brand_id_snapshot",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="aiusagerecord",
            name="content_draft_id_snapshot",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="aiusagerecord",
            name="content_generation_job_id_snapshot",
            field=models.CharField(blank=True, max_length=64),
        ),
        migrations.AddField(
            model_name="aiusagerecord",
            name="carousel_visual_job_id_snapshot",
            field=models.CharField(blank=True, max_length=64),
        ),
    ]
