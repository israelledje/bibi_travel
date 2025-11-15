from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('b_services', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='service',
            name='image',
            field=models.ImageField(blank=True, null=True, upload_to='services/images/', verbose_name='Image'),
        ),
        migrations.AddField(
            model_name='service',
            name='requirements',
            field=models.TextField(blank=True, verbose_name='Prérequis'),
        ),
        migrations.AddField(
            model_name='service',
            name='processing_time',
            field=models.CharField(blank=True, max_length=100, verbose_name='Délai de traitement'),
        ),
        migrations.AddField(
            model_name='service',
            name='price_range',
            field=models.CharField(blank=True, max_length=100, verbose_name='Fourchette de prix'),
        ),
    ] 