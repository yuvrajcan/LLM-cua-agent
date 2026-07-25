# 1. Use the official lightweight Python image
FROM python:3.11-slim

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Copy your requirements file first (this caches dependencies to save time later)
COPY requirements.txt .

# 4. Install the required Python packages
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the rest of your application code into the container
COPY . .

# 6. Expose the port FastAPI runs on
EXPOSE 8000

# 7. The command to run your server when the container starts
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080", "--reload"]