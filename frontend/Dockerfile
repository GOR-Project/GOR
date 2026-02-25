FROM node:20

WORKDIR /app

COPY package*.json /app/
RUN npm install

COPY . /app/


ENV PATH /app/node_modules/.bin:$PATH

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
