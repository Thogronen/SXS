import { createServer } from 'http';
import { readFileSync } from 'fs';
import { join } from 'path';
import { Api } from '../rust/target/debug/deps/sxs_sim';

const gameJson = readFileSync(join(__dirname, '../data/game.json'), 'utf8');
const rulesJson = readFileSync(join(__dirname, '../data/rules.json'), 'utf8');
const petsJson = readFileSync(join(__dirname, '../data/pets.json'), 'utf8');

const api = new Api(gameJson, rulesJson, Some(petsJson));

const server = createServer((req, res) => {
    if (req.method === 'POST' && req.url === '/api') {
        let body = '';
        req.on('data', chunk => {
            body += chunk.toString();
        });
        req.on('end', () => {
            const response = api.handle(body);
            res.writeHead(200, { 'Content-Type': 'application/json' });
            res.end(response);
        });
    } else if (req.method === 'GET' && req.url === '/pets_tierlist') {
        const request = JSON.stringify({ op: 'pets_tierlist', cls: 'your_class', boss: 123, level: 50 });
        const response = api.handle(request);
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(response);
    } else {
        res.writeHead(404, { 'Content-Type': 'text/plain' });
        res.end('Not Found');
    }
});

server.listen(3000, () => {
    console.log('Server is running on http://localhost:3000');
});