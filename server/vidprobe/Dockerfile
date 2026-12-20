FROM python:3-alpine
RUN apk add --no-cache ffmpeg
COPY vidprobe.py /vidprobe.py
CMD ["python", "-u", "/vidprobe.py"]
