FROM python:3.12-slim
WORKDIR /app
RUN mkdir /data && chown 1000 /data
COPY --chmod=644 app.py index.html ./
ENV DB=/data/market.db
USER 1000
EXPOSE 8000
CMD ["python","app.py"]
