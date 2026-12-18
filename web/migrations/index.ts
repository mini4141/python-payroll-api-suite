import * as migration_20261218_183006_initial from './20261218_183006_initial';

export const migrations = [
  {
    up: migration_20261218_183006_initial.up,
    down: migration_20261218_183006_initial.down,
    name: '20261218_183006_initial'
  },
];
