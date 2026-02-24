import logging
import os
from logging.handlers import RotatingFileHandler
from datetime import datetime


def get_logger(b10_input_file, log_dir='logs'):
   try:
      # Define log file name based on the input file name
      log_file_name = f"{b10_input_file}_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.log"
      log_file = os.path.join(log_dir, log_file_name)

      # Configure logger
      logger = logging.getLogger(f"{b10_input_file}_logger")
      logger.setLevel(logging.DEBUG)  # Set the desired log level

      # Create handlers
      file_handler = RotatingFileHandler(log_file, maxBytes=20000000, backupCount=5)
      stream_handler = logging.StreamHandler()

      # Set log format
      formatter = logging.Formatter("%(asctime)s - %(name)s - %(levelname)s - %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
      file_handler.setFormatter(formatter)
      stream_handler.setFormatter(formatter)

      # Add handlers to the logger
      logger.addHandler(file_handler)
      logger.addHandler(stream_handler)
   except Exception as e:
      print(e)
   return logger, log_file_name