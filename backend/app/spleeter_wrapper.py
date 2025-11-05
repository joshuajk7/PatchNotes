import os
import subprocess
import shutil
import logging

logger = logging.getLogger(__name__)


def run_spleeter(input_path: str, out_dir: str) -> bool:
	"""
	Run Spleeter (4stems) on input_path and place resulting WAV stems into out_dir/stems.

	Uses the spleeter CLI which should be installed in the environment (package `spleeter`).
	Returns True on success, False on failure.
	"""
	try:
		tmp_out = os.path.join(out_dir, "spleeter_output")
		os.makedirs(tmp_out, exist_ok=True)
		# Run spleeter via CLI: output will be tmp_out/<track_basename>/{vocals,drums,bass,other}.wav
		cmd = [
			"spleeter",
			"separate",
			"-p",
			"spleeter:4stems",
			"-o",
			tmp_out,
			input_path,
		]
		logger.info("Running spleeter: %s", " ".join(cmd))
		subprocess.run(cmd, check=True)

		base = os.path.splitext(os.path.basename(input_path))[0]
		source_dir = os.path.join(tmp_out, base)
		stems_dir = os.path.join(out_dir, "stems")
		if not os.path.isdir(source_dir):
			logger.error("Spleeter output not found at %s", source_dir)
			return False
		os.makedirs(stems_dir, exist_ok=True)

		# Move any wav files produced into stems_dir
		for fname in os.listdir(source_dir):
			if fname.lower().endswith(".wav"):
				src = os.path.join(source_dir, fname)
				dst = os.path.join(stems_dir, fname)
				try:
					shutil.move(src, dst)
				except Exception:
					# fallback to copy
					shutil.copy2(src, dst)

		# Cleanup temporary spleeter output
		try:
			shutil.rmtree(tmp_out)
		except Exception:
			pass
		logger.info("Spleeter completed, stems in %s", stems_dir)
		return True
	except subprocess.CalledProcessError as e:
		logger.exception("Spleeter failed: %s", e)
		return False
	except Exception as e:
		logger.exception("Unexpected error running spleeter: %s", e)
		return False
