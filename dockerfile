# Use the official Python image from the Docker Hub
FROM python:3.13

# Set the working directory
WORKDIR /usr/src/app

# Copy the requirements file and install the dependencies
COPY requirements.txt ./
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Set environment variables for Flask
ENV FLASK_APP=app.py
ENV FLASK_RUN_HOST=0.0.0.0

# Expose the port the app runs on
EXPOSE 8000

# Command to run the application
CMD ["flask", "run"]
