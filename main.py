from src.etl import main as run_etl
from src.statistics import run_statistics
from src.commentary import run_commentary

if __name__ == '__main__':
    run_etl()
    run_statistics()
    run_commentary()
