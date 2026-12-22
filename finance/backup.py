import os
import subprocess
from datetime import datetime
from pathlib import Path

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.http import require_POST


@require_POST
def create_db_backup(request):
    backup_dir = Path(settings.DB_BACKUP_DIR)
    keep = settings.DB_BACKUP_KEEP

    try:
        backup_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return JsonResponse(
            {'error': f'Не удалось создать папку {backup_dir}: {e}'},
            status=500,
        )

    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'finance_db_{timestamp}.sql'
    filepath = backup_dir / filename

    db = settings.DATABASES['default']
    env = os.environ.copy()
    env['PGPASSWORD'] = db['PASSWORD']

    cmd = [
        'pg_dump',
        '-h', str(db.get('HOST', 'localhost')),
        '-p', str(db.get('PORT', '5432')),
        '-U', str(db.get('USER', '')),
        '-Fp',
        '-f', str(filepath),
        str(db['NAME']),
    ]

    try:
        result = subprocess.run(
            cmd, env=env, capture_output=True, text=True, timeout=300,
        )
    except FileNotFoundError:
        return JsonResponse(
            {'error': 'pg_dump не найден. Установите postgresql-client: '
                      'sudo apt install postgresql-client'},
            status=500,
        )
    except subprocess.TimeoutExpired:
        return JsonResponse(
            {'error': 'pg_dump не завершился за 300 секунд'},
            status=504,
        )

    if result.returncode != 0:
        return JsonResponse(
            {'error': 'pg_dump вернул ошибку',
             'stderr': result.stderr.strip()},
            status=500,
        )

    # Ротация: удаляем старые дампы сверх DB_BACKUP_KEEP
    dumps = sorted(backup_dir.glob('finance_db_*.dump'), key=lambda p: p.stat().st_mtime)
    removed = []
    if keep > 0 and len(dumps) > keep:
        for old in dumps[:-keep]:
            try:
                old.unlink()
                removed.append(old.name)
            except OSError:
                pass

    size = filepath.stat().st_size
    return JsonResponse({
        'ok': True,
        'file': str(filepath),
        'filename': filename,
        'size_bytes': size,
        'removed_old': removed,
    })