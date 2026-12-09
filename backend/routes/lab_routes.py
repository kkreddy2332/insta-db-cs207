from flask import Blueprint, jsonify, request
import os
from backend.transactions_service import TransactionsService
from backend.triggers_service import TriggersService

lab_bp = Blueprint('lab', __name__, url_prefix='/api/lab')

@lab_bp.route('/transactions', methods=['GET'])
def get_transactions():
    """
    Returns the catalog of transactions segregated from SQL code.
    Matches CS257 Tutorial structure.
    """
    return jsonify({
        'success': True,
        'transactions': TransactionsService.get_all_transactions()
    })

@lab_bp.route('/transactions/run/<tx_id>', methods=['POST'])
def run_transaction(tx_id):
    """
    Runs transaction live against MySQL (or high-fidelity simulation)
    and returns tabular Before, Inside, and After states.
    """
    result = TransactionsService.execute_transaction_live(tx_id)
    return jsonify(result)

@lab_bp.route('/triggers', methods=['GET'])
def get_triggers():
    """
    Returns the catalog of validation and reactive triggers with ECA breakdown.
    """
    return jsonify({
        'success': True,
        'triggers': TriggersService.get_all_triggers()
    })

@lab_bp.route('/triggers/test/<trigger_id>', methods=['POST'])
def test_trigger(trigger_id):
    """
    Executes a positive or negative test case for the trigger and returns the error code.
    """
    result = TriggersService.test_trigger_live(trigger_id)
    return jsonify(result)

@lab_bp.route('/sql-files/<filename>', methods=['GET'])
def get_sql_file(filename):
    """
    Endpoint for viva presentation: retrieves the pure SQL file content
    so the student can project/explain raw SQL without Python code.
    """
    safe_files = {
        'transactions.sql': 'sql/transactions.sql',
        'triggers.sql': 'sql/triggers.sql',
        'schema.sql': 'sql/01_schema.sql',
        'sample_data.sql': 'sql/03_sample_data.sql',
        'queries.sql': 'sql/04_queries_and_objects.sql'
    }
    rel_path = safe_files.get(filename)
    if not rel_path:
        return jsonify({'success': False, 'error': 'Invalid SQL file'}), 404

    base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    full_path = os.path.join(base_dir, rel_path)

    if not os.path.exists(full_path):
        return jsonify({'success': False, 'error': f"File not found: {rel_path}"}), 404

    with open(full_path, 'r', encoding='utf-8') as f:
        content = f.read()

    return jsonify({
        'success': True,
        'filename': filename,
        'path': rel_path,
        'content': content
    })
