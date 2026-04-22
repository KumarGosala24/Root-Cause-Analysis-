FROM node:18-alpine

WORKDIR /app

# Copy package files first for better caching
COPY package*.json ./
RUN npm install

# Copy the rest of the code
COPY . .

# Vite dev server port
EXPOSE 5173

# Command is already in docker-compose, but this is a good fallback
CMD ["npm", "run", "dev", "--", "--host"]