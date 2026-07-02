-- Crear tablas para AquaSmart
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS aquariums (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    volume_liters DOUBLE PRECISION NOT NULL,
    target_ph DOUBLE PRECISION NOT NULL DEFAULT 7.0,
    target_temp_c DOUBLE PRECISION NOT NULL DEFAULT 24.0,
    target_ammonia DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS species (
    id SERIAL PRIMARY KEY,
    common_name VARCHAR(100) NOT NULL,
    scientific_name VARCHAR(150) NOT NULL,
    min_ph DOUBLE PRECISION NOT NULL,
    max_ph DOUBLE PRECISION NOT NULL,
    min_temp_c DOUBLE PRECISION NOT NULL,
    max_temp_c DOUBLE PRECISION NOT NULL,
    aggression_level VARCHAR(30) NOT NULL, -- peaceful, semi-aggressive, aggressive
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS fish (
    id SERIAL PRIMARY KEY,
    aquarium_id INTEGER REFERENCES aquariums(id) ON DELETE CASCADE,
    species_id INTEGER REFERENCES species(id) ON DELETE RESTRICT,
    nickname VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insertar Datos Semilla
INSERT INTO users (username, email, password_hash) VALUES 
('erick_q', 'erick@example.com', '$2b$12$EixZaYVK1fsAH1ptnb8P9u6F1tO./TqS8i4Bw7XQ7.P13nUqWn.2C'),
('miguel_p', 'miguel@example.com', '$2b$12$EixZaYVK1fsAH1ptnb8P9u6F1tO./TqS8i4Bw7XQ7.P13nUqWn.2C'),
('jordan_p', 'jordan@example.com', '$2b$12$EixZaYVK1fsAH1ptnb8P9u6F1tO./TqS8i4Bw7XQ7.P13nUqWn.2C');

INSERT INTO aquariums (name, user_id, volume_liters, target_ph, target_temp_c, target_ammonia) VALUES
('Acuario Disco Erick', 1, 200.0, 6.2, 28.0, 0.0),
('Gambario Neocaridina', 1, 30.0, 7.2, 22.0, 0.0),
('Comunitario Miguel', 2, 120.0, 7.0, 25.0, 0.0);

INSERT INTO species (common_name, scientific_name, min_ph, max_ph, min_temp_c, max_temp_c, aggression_level) VALUES
('Pez Disco', 'Symphysodon aequifasciatus', 5.5, 6.5, 26.0, 31.0, 'peaceful'),
('Neon Tetra', 'Paracheirodon innesi', 5.0, 7.0, 20.0, 26.0, 'peaceful'),
('Betta Splendens', 'Betta splendens', 6.0, 7.5, 24.0, 30.0, 'aggressive'),
('Gamba Cereza', 'Neocaridina davidi', 6.5, 8.0, 18.0, 28.0, 'peaceful'),
('Pez Ángel (Escalar)', 'Pterophyllum scalare', 6.0, 7.5, 24.0, 30.0, 'semi-aggressive'),
('Goldfish Comun', 'Carassius auratus', 7.0, 8.0, 10.0, 22.0, 'peaceful');

INSERT INTO fish (aquarium_id, species_id, nickname) VALUES
(1, 1, 'Rey Disco'),
(1, 2, 'Neon 1'),
(1, 2, 'Neon 2'),
(2, 4, 'Cerecita'),
(3, 5, 'Ángel Guardian'),
(3, 2, 'Neon Comunitario');
