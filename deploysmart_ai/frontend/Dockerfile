FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
EXPOSE 3043
ENV PORT 3043
# FORCE PORT 3043 even if package.json says otherwise
CMD ["npm", "run", "dev", "--", "-p", "3043"]