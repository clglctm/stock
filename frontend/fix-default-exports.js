const fs = require('fs');
const path = require('path');

// Files to fix
const filesToFix = [
  'src/components/index.ts'
];

// Comment out pattern
const oldPattern = /export \{ default as ([^\}]+?)\} from '([^'\n]+?)\};/n/;
const newPattern = "// Commented out: default as \n";

filesToFix.forEach(filePath => {
  try {
    let content = fs.readFileSync(filePath, 'utf8');
    content = content.replace(oldPattern, newPattern);
    fs.writeFileSync(filePath, content, 'utf8');
    console.log(`Fixed: ${filePath}`);
  } catch (error) {
    console.error(`Error fixing ${filePath}:`, error.message);
  }
});

console.log('✅ All files fixed!');
