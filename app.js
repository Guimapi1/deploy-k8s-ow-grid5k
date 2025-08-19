const http = require('http');
const os = require('os');

console.log("Kubia server starting...");

var handler = function(request, response) {
    response.writeHead(200);
    response.end("You've hit " + os.hostname() + "\n");
    console.log("Received request from " + request.connection.remoteAddress);
};

var www = http.createServer(handler);
www.listen(8080);