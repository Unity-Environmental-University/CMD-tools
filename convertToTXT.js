const fs = require('fs');
const path = require('path');
const readline = require('readline');

/**
 * Convert an SRT file to a TXT file by stripping out timecodes and sequence numbers.
 * param {string} srtFilename - The absolute path to the SRT file.
 */

async function convertSrtToTxt(srtFilename) {
  if (path.extname(srtFilename).toLowerCase() !== '.srt') {
    throw new Error('Please choose an SRT file.');
  }
  const srtDirectory = path.dirname(srtFilename); // Get the directory of the input file and construct the output file path
  const txtFilename = path.join(srtDirectory, path.basename(srtFilename, path.extname(srtFilename)) + '.txt');     // Create the full path for the output TXT file in the same directory as the input.
  
  const srtStream = fs.createReadStream(srtFilename, { encoding: 'utf8' }); // Create a readable stream to read the SRT file.
  const readLine = readline.createInterface({
    input: srtStream, // Input stream to read data from.
    crlfDelay: Infinity
  });

  const output = []; // Initialize an array to store lines from the SRT file that are not timecodes or sequence numbers.

  for await (const line of readLine) {
    const strippedLine = line.trim(); // Remove leading and trailing whitespace from the line.
    if (strippedLine && isNaN(strippedLine) && !strippedLine.includes('-->')) {
    // If the line is not empty, not a number, and does not contain a timecode, add it to the output.
      output.push(strippedLine);
    }
  }

  const rawOutText = output.join('\n');
  const resultText = rawOutText.replace(/\s*\n\s*([a-z]\w+)/g, ' $1');
  // Only create a new transcript after the input was successfully read.
  await fs.promises.writeFile(txtFilename, resultText, { encoding: 'utf8', flag: 'wx' });
  console.log(rawOutText);
  console.log(`Converted "${srtFilename}" to "${txtFilename}"`);
}

// Use the command-line argument for the SRT file path
const srtFile = process.argv[2];
if (!srtFile) { // Check if the SRT file path is provided.
  console.error('Please specify an SRT file path as an argument');
  process.exit(1); // Exit the process with a failure code.
}

convertSrtToTxt(srtFile).catch((error) => {
  console.error(error.code === 'EEXIST'
    ? `Move or rename "${error.path}" before converting.`
    : error.message);
  process.exitCode = 1;
});
