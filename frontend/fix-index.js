const fs = require('fs');
const path = require('path');

const filepath = path.join(__dirname, 'src/components/index.ts');

// Read the file
let content = fs.readFileSync(filepath, 'utf8');

// Replace the problematic lines (lines 7-12)
content = content.replace(
  /export \{ default as StockDataDialogComponent \} from '\.*/g,
  "// Commented out: default as StockDataDialogComponent \} from"
);

// Write back
fs.writeFileSync(filepath, content, 'utf8');

console.log('✅ Fixed index.ts');
