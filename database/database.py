"""
AgriSense Database Layer
SQLite database management for analysis history, fields, operations,
activities, and disease analyses.
"""
import sqlite3
import json
from datetime import datetime
import config


def get_db_connection():
    """Get a database connection with Row factory."""
    conn = sqlite3.connect(config.DATABASE_FILE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize all database tables."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Existing table — preserved
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            nitrogen REAL NOT NULL,
            phosphorus REAL NOT NULL,
            potassium REAL NOT NULL,
            temperature REAL NOT NULL,
            humidity REAL NOT NULL,
            ph REAL NOT NULL,
            rainfall REAL NOT NULL,
            predicted_crop TEXT NOT NULL,
            confidence REAL,
            soil_health TEXT,
            fertilizer_status TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Add optional columns to analysis_history if they don't exist
    _add_column_if_missing(cursor, 'analysis_history', 'weather_summary', 'TEXT')
    _add_column_if_missing(cursor, 'analysis_history', 'disease_result', 'TEXT')
    _add_column_if_missing(cursor, 'analysis_history', 'location_state', 'TEXT')
    _add_column_if_missing(cursor, 'analysis_history', 'location_district', 'TEXT')

    # Fields
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fields (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            area TEXT,
            current_crop TEXT,
            season TEXT,
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Operations
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS operations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            field_id INTEGER,
            operation_type TEXT NOT NULL,
            title TEXT NOT NULL,
            planned_date TEXT,
            status TEXT DEFAULT 'Planned',
            priority TEXT DEFAULT 'Medium',
            notes TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            completed_at TEXT,
            FOREIGN KEY (field_id) REFERENCES fields(id) ON DELETE SET NULL
        )
    ''')

    # Field activities
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS field_activities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            field_id INTEGER,
            activity_type TEXT NOT NULL,
            description TEXT,
            metadata TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (field_id) REFERENCES fields(id) ON DELETE CASCADE
        )
    ''')

    # Disease analyses — NEW for Phase 3
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS disease_analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            image_filename TEXT,
            predicted_class TEXT,
            confidence REAL,
            is_healthy INTEGER DEFAULT 0,
            is_uncertain INTEGER DEFAULT 0,
            crop_type TEXT,
            disease_info TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()


def _add_column_if_missing(cursor, table, column, col_type):
    """Add a column to a table if it doesn't already exist."""
    try:
        cursor.execute(f"SELECT {column} FROM {table} LIMIT 1")
    except sqlite3.OperationalError:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")


# ============================================================
# ANALYSIS HISTORY  (preserved from original)
# ============================================================

def save_analysis(input_data, prediction_result, weather_summary=None,
                  disease_result=None, location_state=None, location_district=None):
    """Save a prediction analysis to history."""
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    pred = prediction_result.get('prediction', {})
    soil_health = prediction_result.get('soil_analysis', {}).get('overall_health', 'N/A')
    fertilizer_status = prediction_result.get('fertilizer_guidance', {}).get('overall_status', 'N/A')

    # Serialize complex objects
    weather_str = json.dumps(weather_summary) if weather_summary else None
    disease_str = json.dumps(disease_result) if disease_result else None

    cursor.execute('''
        INSERT INTO analysis_history
        (timestamp, nitrogen, phosphorus, potassium, temperature, humidity, ph, rainfall,
         predicted_crop, confidence, soil_health, fertilizer_status,
         weather_summary, disease_result, location_state, location_district)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        timestamp,
        input_data.get('N', 0), input_data.get('P', 0), input_data.get('K', 0),
        input_data.get('temperature', 0), input_data.get('humidity', 0),
        input_data.get('ph', 0), input_data.get('rainfall', 0),
        pred.get('crop', 'Unknown'),
        pred.get('confidence', 0),
        soil_health, fertilizer_status,
        weather_str, disease_str, location_state, location_district
    ))
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def get_analysis_history(limit=20):
    """Get recent analysis history."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM analysis_history ORDER BY id DESC LIMIT ?', (limit,))
    rows = cursor.fetchall()
    conn.close()
    results = []
    for row in rows:
        d = dict(row)
        # Deserialize JSON fields
        for field in ('weather_summary', 'disease_result'):
            if d.get(field):
                try:
                    d[field] = json.loads(d[field])
                except (json.JSONDecodeError, TypeError):
                    pass
        results.append(d)
    return results


def get_analysis_by_id(analysis_id):
    """Get a single analysis by ID."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM analysis_history WHERE id = ?', (analysis_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    for field in ('weather_summary', 'disease_result'):
        if d.get(field):
            try:
                d[field] = json.loads(d[field])
            except (json.JSONDecodeError, TypeError):
                pass
    return d


def get_analysis_stats():
    """Get aggregate analysis statistics."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('SELECT COUNT(*) as total FROM analysis_history')
    total = cursor.fetchone()['total']

    cursor.execute('''
        SELECT predicted_crop, COUNT(*) as count
        FROM analysis_history GROUP BY predicted_crop
        ORDER BY count DESC LIMIT 5
    ''')
    top_crops = [dict(row) for row in cursor.fetchall()]

    cursor.execute('SELECT AVG(confidence) as avg_conf FROM analysis_history')
    avg_row = cursor.fetchone()
    avg_confidence = round(avg_row['avg_conf'], 1) if avg_row['avg_conf'] else 0

    cursor.execute('SELECT * FROM analysis_history ORDER BY id DESC LIMIT 1')
    latest_row = cursor.fetchone()
    latest = dict(latest_row) if latest_row else None

    conn.close()
    return {
        'total_analyses': total,
        'top_crops': top_crops,
        'avg_confidence': avg_confidence,
        'latest': latest
    }


def delete_analysis(analysis_id):
    """Delete an analysis record."""
    conn = get_db_connection()
    conn.execute('DELETE FROM analysis_history WHERE id = ?', (analysis_id,))
    conn.commit()
    conn.close()


# ============================================================
# DISEASE ANALYSES — Phase 3
# ============================================================

def save_disease_analysis(image_filename, predicted_class, confidence,
                          is_healthy=False, is_uncertain=False,
                          crop_type=None, disease_info=None):
    """Save a disease analysis result."""
    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().isoformat()
    info_str = json.dumps(disease_info) if disease_info else None

    cursor.execute('''
        INSERT INTO disease_analyses
        (timestamp, image_filename, predicted_class, confidence,
         is_healthy, is_uncertain, crop_type, disease_info)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        timestamp, image_filename, predicted_class, confidence,
        1 if is_healthy else 0, 1 if is_uncertain else 0,
        crop_type, info_str
    ))
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return record_id


def get_disease_history(limit=20):
    """Get recent disease analysis history."""
    conn = get_db_connection()
    rows = conn.execute(
        'SELECT * FROM disease_analyses ORDER BY id DESC LIMIT ?', (limit,)
    ).fetchall()
    conn.close()
    results = []
    for row in rows:
        d = dict(row)
        if d.get('disease_info'):
            try:
                d['disease_info'] = json.loads(d['disease_info'])
            except (json.JSONDecodeError, TypeError):
                pass
        results.append(d)
    return results


# ============================================================
# FIELDS
# ============================================================

def create_field(name, area=None, current_crop=None, season=None, notes=None):
    """Create a new field and return its id."""
    conn = get_db_connection()
    now = datetime.now().isoformat()
    cursor = conn.execute('''
        INSERT INTO fields (name, area, current_crop, season, notes, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (name, area, current_crop, season, notes, now, now))
    field_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return field_id


def get_fields():
    """Get all fields ordered by newest first."""
    conn = get_db_connection()
    rows = conn.execute('SELECT * FROM fields ORDER BY created_at DESC').fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_field(field_id):
    """Get a single field by ID."""
    conn = get_db_connection()
    row = conn.execute('SELECT * FROM fields WHERE id = ?', (field_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_field(field_id, **kwargs):
    """Update field attributes. Returns True if a row was changed."""
    allowed = ['name', 'area', 'current_crop', 'season', 'notes']
    updates = {k: v for k, v in kwargs.items() if k in allowed and v is not None}
    if not updates:
        return False
    updates['updated_at'] = datetime.now().isoformat()
    set_clause = ', '.join(f'{k} = ?' for k in updates)
    values = list(updates.values()) + [field_id]
    conn = get_db_connection()
    conn.execute(f'UPDATE fields SET {set_clause} WHERE id = ?', values)
    conn.commit()
    conn.close()
    return True


def delete_field(field_id):
    """Delete a field and cascade-remove its operations and activities."""
    conn = get_db_connection()
    conn.execute('DELETE FROM operations WHERE field_id = ?', (field_id,))
    conn.execute('DELETE FROM field_activities WHERE field_id = ?', (field_id,))
    conn.execute('DELETE FROM fields WHERE id = ?', (field_id,))
    conn.commit()
    conn.close()
    return True


def get_field_count():
    """Return total number of fields."""
    conn = get_db_connection()
    count = conn.execute('SELECT COUNT(*) as c FROM fields').fetchone()['c']
    conn.close()
    return count


# ============================================================
# OPERATIONS
# ============================================================

OPERATION_TYPES = [
    'Planting', 'Irrigation', 'Fertilization', 'Spraying',
    'Soil Sampling', 'Field Scouting', 'Harvest', 'Maintenance', 'Other'
]
OPERATION_STATUSES = ['Planned', 'In Progress', 'Completed', 'Overdue']
OPERATION_PRIORITIES = ['Low', 'Medium', 'High']


def create_operation(field_id, operation_type, title, planned_date=None,
                     status='Planned', priority='Medium', notes=None):
    """Create a new operation and return its id."""
    conn = get_db_connection()
    now = datetime.now().isoformat()
    cursor = conn.execute('''
        INSERT INTO operations
        (field_id, operation_type, title, planned_date, status, priority, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (field_id if field_id else None, operation_type, title,
          planned_date, status, priority, notes, now))
    op_id = cursor.lastrowid
    conn.commit()
    conn.close()

    if field_id:
        add_field_activity(field_id, 'operation_created',
                           f'Operation created: {title} ({operation_type})')
    return op_id


def get_operations(field_id=None, status=None, operation_type=None, limit=200):
    """Get operations with optional filters."""
    conn = get_db_connection()
    query = '''SELECT o.*, f.name as field_name
               FROM operations o
               LEFT JOIN fields f ON o.field_id = f.id WHERE 1=1'''
    params = []
    if field_id:
        query += ' AND o.field_id = ?'; params.append(field_id)
    if status:
        query += ' AND o.status = ?'; params.append(status)
    if operation_type:
        query += ' AND o.operation_type = ?'; params.append(operation_type)
    query += ' ORDER BY CASE WHEN o.planned_date IS NULL THEN 1 ELSE 0 END, o.planned_date ASC, o.created_at DESC LIMIT ?'
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_operation(op_id):
    """Get a single operation by ID."""
    conn = get_db_connection()
    row = conn.execute('''
        SELECT o.*, f.name as field_name
        FROM operations o LEFT JOIN fields f ON o.field_id = f.id
        WHERE o.id = ?
    ''', (op_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_operation(op_id, **kwargs):
    """Update an operation. Auto-sets completed_at when status becomes Completed."""
    allowed = ['field_id', 'operation_type', 'title', 'planned_date',
               'status', 'priority', 'notes', 'completed_at']
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if not updates:
        return False
    if updates.get('status') == 'Completed' and 'completed_at' not in updates:
        updates['completed_at'] = datetime.now().isoformat()
    set_clause = ', '.join(f'{k} = ?' for k in updates)
    values = list(updates.values()) + [op_id]
    conn = get_db_connection()
    conn.execute(f'UPDATE operations SET {set_clause} WHERE id = ?', values)
    conn.commit()
    conn.close()

    if updates.get('status') == 'Completed':
        op = get_operation(op_id)
        if op and op.get('field_id'):
            add_field_activity(op['field_id'], 'operation_completed',
                               f'Operation completed: {op["title"]}')
    return True


def delete_operation(op_id):
    """Delete an operation."""
    conn = get_db_connection()
    conn.execute('DELETE FROM operations WHERE id = ?', (op_id,))
    conn.commit()
    conn.close()
    return True


def get_operation_stats():
    """Get aggregate operation statistics."""
    conn = get_db_connection()
    total = conn.execute('SELECT COUNT(*) as c FROM operations').fetchone()['c']
    planned = conn.execute("SELECT COUNT(*) as c FROM operations WHERE status='Planned'").fetchone()['c']
    in_progress = conn.execute("SELECT COUNT(*) as c FROM operations WHERE status='In Progress'").fetchone()['c']
    completed = conn.execute("SELECT COUNT(*) as c FROM operations WHERE status='Completed'").fetchone()['c']
    overdue = conn.execute("SELECT COUNT(*) as c FROM operations WHERE status='Overdue'").fetchone()['c']
    conn.close()
    return {
        'total': total, 'planned': planned, 'in_progress': in_progress,
        'completed': completed, 'overdue': overdue,
        'completion_rate': round(completed / total * 100, 1) if total else 0
    }


def check_overdue_operations():
    """Mark planned operations whose planned_date has passed as Overdue."""
    conn = get_db_connection()
    today = datetime.now().strftime('%Y-%m-%d')
    conn.execute('''
        UPDATE operations SET status = 'Overdue'
        WHERE status = 'Planned' AND planned_date IS NOT NULL AND planned_date < ?
    ''', (today,))
    conn.commit()
    conn.close()


# ============================================================
# FIELD ACTIVITIES
# ============================================================

def add_field_activity(field_id, activity_type, description, metadata=None):
    """Record an activity for a field."""
    conn = get_db_connection()
    meta_str = json.dumps(metadata) if metadata else None
    conn.execute('''
        INSERT INTO field_activities (field_id, activity_type, description, metadata, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (field_id, activity_type, description, meta_str, datetime.now().isoformat()))
    conn.commit()
    conn.close()


def get_field_activities(field_id, limit=20):
    """Get activities for a specific field."""
    conn = get_db_connection()
    rows = conn.execute('''
        SELECT * FROM field_activities WHERE field_id = ?
        ORDER BY created_at DESC LIMIT ?
    ''', (field_id, limit)).fetchall()
    conn.close()
    results = []
    for row in rows:
        d = dict(row)
        if d.get('metadata'):
            try:
                d['metadata'] = json.loads(d['metadata'])
            except (json.JSONDecodeError, TypeError):
                pass
        results.append(d)
    return results


def get_recent_activities(limit=10):
    """Get recent activities across all fields."""
    conn = get_db_connection()
    rows = conn.execute('''
        SELECT a.*, f.name as field_name
        FROM field_activities a
        LEFT JOIN fields f ON a.field_id = f.id
        ORDER BY a.created_at DESC LIMIT ?
    ''', (limit,)).fetchall()
    conn.close()
    results = []
    for row in rows:
        d = dict(row)
        if d.get('metadata'):
            try:
                d['metadata'] = json.loads(d['metadata'])
            except (json.JSONDecodeError, TypeError):
                pass
        results.append(d)
    return results


# Auto-initialize on import
init_db()
