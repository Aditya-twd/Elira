const fs = require('fs');
const path = require('path');

const blockedPatterns = [
  /"name"\s*:\s*"axios"[\s\S]*?"version"\s*:\s*"1\.14\.1"/m,
  /"name"\s*:\s*"axios"[\s\S]*?"version"\s*:\s*"0\.30\.4"/m,
  /"name"\s*:\s*"plain-crypto-js"[\s\S]*?"version"\s*:\s*"4\.2\.1"/m,
  /"axios"\s*:\s*"1\.14\.1"/m,
  /"axios"\s*:\s*"0\.30\.4"/m,
  /"plain-crypto-js"\s*:\s*"4\.2\.1"/m,
];

const packageJsonPath = process.env.npm_package_json;
if (!packageJsonPath) {
  process.exit(0);
}

const projectDir = path.dirname(packageJsonPath);
const filesToCheck = [
  path.join(projectDir, 'package.json'),
  path.join(projectDir, 'package-lock.json'),
];

for (const filePath of filesToCheck) {
  if (!fs.existsSync(filePath)) {
    continue;
  }

  const content = fs.readFileSync(filePath, 'utf8');
  const matched = blockedPatterns.some((pattern) => pattern.test(content));
  if (matched) {
    console.error(`Security guard blocked install due to compromised dependency pattern in ${filePath}`);
    process.exit(1);
  }
}

process.exit(0);
