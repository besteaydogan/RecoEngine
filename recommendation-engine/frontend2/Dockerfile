FROM node:20-alpine
WORKDIR /app

# VS Code'un terminali düzgün kullanabilmesi için bash ekliyoruz
RUN apk update && apk add bash git

EXPOSE 5173

# Konteynerin kapanmasını engeller, sen "Attach" olana kadar bekler
CMD ["sleep", "infinity"]