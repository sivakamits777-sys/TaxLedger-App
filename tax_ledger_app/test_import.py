import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'LEDGER'))
import standalone_ledger_model
print("Imported from:", standalone_ledger_model.__file__)
print("Has get_all_ledgers?", hasattr(standalone_ledger_model.StandaloneLedgerModel, "get_all_ledgers"))
