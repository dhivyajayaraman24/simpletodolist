module.exports = {
  testEnvironment: 'node',
  collectCoverageFrom: ['src/smoke.test.cjs'],
  forceCoverageMatch: ['**/src/smoke.test.cjs'],
  coveragePathIgnorePatterns: ['/node_modules/'],
};
