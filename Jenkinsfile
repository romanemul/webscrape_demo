pipeline {
    agent any
    stages {
        stage("Test") {
            steps {
                sh "docker-compose up --build -d"
                sh "pip install newman"
                sh "newman run postman_collection.json"
                sh "docker-compose down"
            }
        }
    }
}