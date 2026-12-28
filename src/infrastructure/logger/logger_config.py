import logging
from datetime import date, datetime, timedelta
from pathlib import Path

PREFIXO = "portal"
DIAS_RETENCAO = 7
FORMATO = logging.Formatter("%(asctime)s | %(name)s | %(levelname)s | %(message)s")


class DailyFileHandler(logging.FileHandler):
    """Um arquivo por dia. Troca de arquivo sozinho na virada e apaga os mais antigos que a retenção."""

    def __init__(self, log_dir: Path, prefix: str = PREFIXO, retention_days: int = DIAS_RETENCAO) -> None:
        self.log_dir = log_dir
        self.prefix = prefix
        self.retention_days = retention_days
        self.current_date = self._hoje()
        self.log_dir.mkdir(parents=True, exist_ok=True)
        super().__init__(str(self._build_log_path(self.current_date)), encoding="utf-8", delay=True)
        self._cleanup_old_files()

    def emit(self, record: logging.LogRecord) -> None:
        # handle() já segura a trava do handler, então a troca não disputa com outra thread.
        if self._hoje() != self.current_date:
            self._rotate()
        super().emit(record)

    def _rotate(self) -> None:
        if self.stream:
            self.stream.close()
            self.stream = None
        self.current_date = self._hoje()
        self.baseFilename = str(self._build_log_path(self.current_date).absolute())
        self._cleanup_old_files()

    def _hoje(self) -> date:
        return datetime.now().date()

    def _build_log_path(self, target_date: date) -> Path:
        return self.log_dir / f"{self.prefix}-{target_date:%Y-%m-%d}.log"

    def _cleanup_old_files(self) -> None:
        corte = self._hoje() - timedelta(days=self.retention_days - 1)
        for log_file in self.log_dir.glob(f"{self.prefix}-*.log"):
            try:
                if date.fromisoformat(log_file.stem.removeprefix(f"{self.prefix}-")) < corte:
                    log_file.unlink()
            except (ValueError, OSError):
                continue


def configurar_logs(log_dir: Path) -> None:
    """Chamado só pela linha de comando: importar um módulo não cria pasta nem arquivo."""
    logger = logging.getLogger(PREFIXO)
    logger.setLevel(logging.INFO)
    if logger.handlers:
        return
    arquivo = DailyFileHandler(log_dir)
    arquivo.setFormatter(FORMATO)
    logger.addHandler(arquivo)
