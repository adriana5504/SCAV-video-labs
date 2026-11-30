# AI code review

## Prompts used
1. “Review this repository’s Python code for correctness, robustness, readability, and maintainability. Prioritize concrete findings and explain their impact.”
2. “Create pytest unit tests for each class and public method. Include normal cases, boundary cases, and round-trip properties. Do not claim tests were run unless you actually run them.”
3. “Critically evaluate the review suggestions and identify which should be accepted or rejected, with reasons.”

## Review summary
The repository is a practical image/video-processing lab. The implementation is understandable for coursework, but several functions rely on implicit assumptions (8×8 blocks, grayscale input, valid dimensions, installed FFmpeg) and external commands are not checked.

## Suggestion decision table

| Suggestion | Decision | Why |
|---|---|---|
| Replace `shell=True` in `subprocess.run` when passing an argument list | Accepted | `shell=True` is unnecessary here, is platform-dependent, and can prevent arguments from being interpreted as intended. Use `shell=False` (the default). |
| Set `check=True` and handle `FileNotFoundError` / `CalledProcessError` in both resize methods | Accepted | A failed FFmpeg command can currently look like a successful call because its return code is ignored. |
| Validate dimensions and input/output paths before invoking FFmpeg | Accepted | Non-positive dimensions and missing paths should produce clear errors rather than opaque FFmpeg failures. |
| Make `zigzag` support rectangular matrices | Accepted with scope caveat | It currently uses one dimension for both axes. Generalizing is useful, but if the lab explicitly defines only square JPEG blocks, documenting and validating square input is also reasonable. |
| Remove the fixed 8×8 size from `inverse_zigzag` | Rejected as a required change | JPEG’s DCT blocks are 8×8 in this implementation. A general version is optional; the immediate improvement is to validate that the input has 64 values and explain the constraint. |
| Add validation for `dct_encode`/`dct_decode` inputs | Accepted | These methods depend on 8×8 blocks and compatible quality values. Explicit checks make failures understandable. |
| Change all color conversion formulas | Rejected | The implemented coefficients correspond to commonly used BT.601/JPEG-style conversions. The more relevant issue is that “YUV” is used where the values are technically YCbCr, and integer truncation in the limited-range forward method affects precision. |
| Add a shape check to `calculate_psnr` | Accepted | Comparing arrays of different shapes should not silently broadcast or produce a misleading metric. |
| Store the original image shape in the DWT codec | Accepted | Wavelet reconstruction of odd-sized images may produce a different shape. The decoder should crop to the original dimensions or document the even-size restriction. |
| Report mini-JPEG “compressed size” as actual bytes | Rejected unless serialization is implemented | The current RLE stream is a Python list of values, not a byte-level file format. A byte count should not be presented as a real encoded file size without defining serialization and overhead. |

## Test execution
The test file is `test_first_seminar.py`. Run from the repository root:

```bash
python -m pip install pytest numpy opencv-python matplotlib PyWavelets scipy
python -m pytest -q
```

The tests cover both classes and their public methods, including FFmpeg invocation via monkeypatch so FFmpeg is not required for those unit tests. I have not claimed a successful test run here; execute the command in the same environment as the lab. If a test fails, inspect whether the assertion conflicts with the intended specification or exposes a defect in the implementation. A test failure caused by an incorrect expectation is the test author’s fault; a reproducible mismatch with the documented behavior is the implementation’s fault.


### Test execution

Command: `python -m pytest -q`

First run: 21 passed, 3 failed.

The three failures occurred in `test_mini_jpeg_encode_decode_shape`. The AI-generated test expected two return values from `mini_jpeg_encode()`, but the method returns three. This was an error in the generated test, not evidence of a failure in the implementation.

After correcting the test to collect all three values and pass the original and padded shapes to the decoder, the tests passed.

Final run: **24 passed, 14 warnings**.

## Prompts used

1. Review the Python code in my repository. Identify potential bugs, weaknesses, and improvements in correctness, robustness, readability, and maintainability. Explain each finding and why it matters.
2. Create pytest unit tests for the classes and their methods. Include normal cases, boundary cases, and round-trip tests where appropriate.
3. Review the generated tests critically. Check that they match the actual method signatures and return values, and explain whether any failures come from the tests or from the implementation.


## Review suggestions and evaluation

| Suggestion | Decision | Reason |
|---|---|---|
| Validate the input dimensions and expected shapes in methods such as `zigzag`, `inverse_zigzag`, and the DCT functions. | Accepted | These methods assume specific matrix dimensions. Validating inputs would make errors easier to understand and prevent unexpected behavior with invalid data. |
| Make `zigzag` support rectangular matrices, or explicitly reject non-square input. | Accepted | The current implementation assumes a square matrix. Supporting rectangular matrices would make the method more general; otherwise, explicit validation would clarify its limitation. |
| Validate the length of the input passed to `inverse_zigzag`, which reconstructs an 8×8 block. | Accepted | The method expects exactly 64 coefficients. Checking this would prevent confusing errors when the input has an incorrect length. |
| Improve error handling in the FFmpeg resize methods and check whether the external command succeeds. | Accepted | The code should report a useful error if FFmpeg is unavailable or the resize operation fails, rather than continuing as if it succeeded. |
| Use `shell=False` when calling FFmpeg with a list of arguments. | Accepted | The command is already provided as a list, so `shell=True` is unnecessary and can introduce avoidable command-handling risks. |
| Rename the YUV conversion methods or clarify their documentation because the equations use YCbCr-style components. | Accepted | Clear naming and documentation would avoid confusion between YUV and YCbCr, especially for readers comparing the code with image and video standards. |
| Treat the PSNR result as an error when the images are identical, instead of returning infinity. | Rejected | An infinite PSNR value is mathematically expected when the mean squared error is zero. The result should be documented or handled by the caller, not treated as an invalid calculation. |
| Add more validation for malformed RLE streams and invalid image dimensions. | Accepted | These checks would make the encoder and decoder more robust when they receive unexpected input. |