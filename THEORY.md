# Theory and Mathematical Formulation

This document is the theoretical companion to the source code. The notation follows the scalar formulations in Öten and de Figueiredo (2004). The RGB implementation applies these scalar procedures separately to each color channel.

## 1. Image model and local neighborhood

Let the clean RGB image be `f(x,y,c)` and the observed image be `g(x,y,c)`, where `c` is one of R, G, B. For additive corruption:

\[
 g(x,y,c)=f(x,y,c)+n(x,y,c).
\]

The implementation normalizes image intensities to `[0,1]`. A square local neighborhood of odd side length `w` contains `n=w^2` scalar samples per channel. For the supported odd square windows (3x3, 5x5, 7x7), `n` is odd and can be written as `n=2N+1`.

At image boundaries, neighborhoods are completed by reflection padding. This avoids shrinking the output but imposes a boundary-extension assumption.

## 2. Order statistics and alpha-trimmed mean

Given local samples `x_1,...,x_n`, sort them in nondecreasing order:

\[
 x_{(1)}\le x_{(2)}\le \cdots \le x_{(n)}.
\]

For `0 <= alpha < 0.5`, define `k=floor(alpha*n)`. The inner alpha-trimmed mean removes the `k` smallest and `k` largest samples:

\[
 m_n(\alpha)=\frac{1}{n-2k}\sum_{j=k+1}^{n-k}x_{(j)}.
\]

The parameter alpha is the fraction trimmed from **each tail**, not the total fraction. The total trimmed fraction is approximately `2*alpha`. At `alpha=0`, the estimator is the arithmetic mean. As alpha approaches 0.5, the retained central set approaches the median. The estimator is robust to a limited number of extreme observations while retaining more averaging than a median filter.

## 3. Baseline filters

### 3.1 Arithmetic mean

\[
 y=\frac{1}{n}\sum_{j=1}^{n}x_j.
\]

All samples contribute equally. It is effective for independent, zero-mean, short-tailed noise in locally smooth regions, but is sensitive to outliers and edges.

### 3.2 Median

For odd n:

\[
 y=x_{(N+1)}.
\]

The median is an order-statistic estimator with a 50% breakdown point. It is robust to impulsive outliers but can remove fine detail and texture.

### 3.3 Fixed alpha-trimmed mean

The same order-statistic calculation as Section 2 is used with a fixed alpha (default 0.20). It provides a baseline between averaging and median filtering, but cannot adapt its trimming amount to each local neighborhood.

## 4. Taguchi adaptive filter (Filter II)

The 2004 paper describes the Taguchi filter using local signal activity and an input estimate of noise variance. Let `s_i^2` denote the observed local sample variance and `sigma_n^2(i)` the noise variance for that neighborhood. First estimate signal variance after subtracting noise variance:

\[
 \widehat{\sigma}_{s}^{2}(i)=\max\left(s_i^2-\sigma_n^2(i),0\right).
\]

The activity coefficient is:

\[
 k_i=\frac{\widehat{\sigma}_{s}^{2}(i)}{\widehat{\sigma}_{s}^{2}(i)+\sigma_n^2(i)},\qquad 0\le k_i\le 1.
\]

The selected alpha is:

\[
 \alpha_i=\frac{(n-1)k_i}{2n}.
\]

The output is `m_n(alpha_i)`. When the observed variation is mostly explained by noise, the estimated signal variance approaches zero and alpha approaches zero, producing mean-like behavior. When local signal activity is high relative to noise variance, alpha increases and more extreme observations are trimmed.

**Critical dependency:** Taguchi requires a noise-variance input. The paper discusses robust estimation using local MAD values (Section III, Eq. (15)). This project implements a median of local scaled-MAD estimates separately per RGB channel. It is an estimate, not a guarantee; textured windows and edges can bias it. An optional oracle mode uses the analytic variance map from the synthetic corruption generator. Oracle results must be reported separately because that information is not available in ordinary blind denoising.

## 5. Jaeckel adaptive filter (Filter III)

Jaeckel's estimator selects alpha by minimizing an estimate of the asymptotic variance of the alpha-trimmed mean. The paper uses a Winsorized variance estimate computed from sorted local samples.

For candidate `alpha=k/n` (so that alpha*n is an integer), let `m_n(alpha)` be the trimmed mean and let the retained endpoints be `x_(k+1)` and `x_(n-k)`, using one-based indexing. The implemented criterion is:

\[
 V_n(\alpha)=\frac{1}{(1-2\alpha)^2}\left[
 \frac{1}{n}\sum_{j=k+1}^{n-k}(x_{(j)}-m_n(\alpha))^2
 +\alpha(x_{(k+1)}-m_n(\alpha))^2
 +\alpha(x_{(n-k)}-m_n(\alpha))^2
 \right].
\]

The selected parameter is:

\[
 \widehat{\alpha}_{opt}=\underset{\alpha\in\mathcal{A}}{\operatorname{argmin}}\;V_n(\alpha),
\]

where the discrete candidate set is constrained by `[alpha_min, alpha_max]` and remains below 0.5. Defaults are 0.15 and 0.45, consistent with the range discussed in the paper's experiments. The output is the trimmed mean at the minimizing alpha.

Jaeckel's method requires evaluating several candidate alphas in each window, so it is more computationally demanding than a single fixed-alpha filter.

## 6. Filter I Restrepo-Bovik (theoretical context; not executed)

The 2004 paper also reviews Filter I from Restrepo and Bovik. The earlier adaptive order-statistic method uses a local tail-impulsivity statistic to select among inner/outer trimmed-mean estimators and a quasi-range statistic to identify edges. Its thresholds are calibrated by Monte Carlo experiments and depend on sample size and the assumed generalized-exponential noise family. This project does not include a partial approximation as an executable algorithm. The 2004 paper's final comparison instead focuses on Taguchi, Jaeckel, and the proposed symmetry-based filter; its conclusion reports that Filter I is sensitive to deviations from the assumed symmetric unimodal noise model.

## 7. Proposed symmetry-based adaptive filter

This is the main method of the 2004 paper (Section IV). It uses the symmetry behavior of the underlying local distribution rather than a preselected noise family.

For `n=2N+1` sorted samples, define central sums and averages for radius `i`:

\[
 S(i)=\sum_{j=N-i}^{N+i}x_{(j)},\qquad
 A_i=\frac{S(i)}{2i+1},\qquad i=0,1,\ldots,N.
\]

`A_0` is the median and `A_N` is the ordinary mean. The average `A_i` corresponds to a discrete alpha-trimmed mean with per-tail alpha:

\[
 \alpha_i=\frac{N-i}{n}.
\]

For a symmetric distribution, the paper derives a zero-derivative condition for the asymptotic trimmed-mean function. Its finite-sample test compares successive discrete averages. For candidate `alpha_i=(N-i)/n`, the candidate mean is `m(alpha_i)=A_i` and the adjacent less-trimmed mean is `m(alpha_i-1/n)=A_(i+1)`. Therefore the implementation tests:

\[
 D_i=n|A_i-A_{i+1}|\le T,\qquad i=0,1,\ldots,N-1.
\]

The search starts from the largest candidate alpha (the median-side estimate) and decreases alpha. When a candidate passes, **that candidate's own average `A_i`** is retained. A neighborhood stops at its first failing candidate; the last passing candidate is the output. The full mean `A_N` is used in the last finite difference but is not itself a candidate, because the paper's condition restricts `alpha >= 1/n`. If no candidate passes, the implementation uses the median as a conservative fallback. The threshold `T` controls tolerance to deviations from symmetry. The paper uses `T=0.5` in its reported comparisons.

This finite-sample condition is a local decision rule, not a proof that the noise distribution is globally symmetric. The method can be affected by small sample sizes, edge mixtures, clipping, and strongly asymmetric or multimodal local distributions. Those are precisely useful cases for the experimental analysis.

## 8. Noise models

Let `f` be a normalized clean channel value. The program supports:

### 7.1 Additive Gaussian noise

\[
 g=f+n,\qquad n\sim\mathcal{N}(0,\sigma^2).
\]

Theoretical noise variance is `sigma^2`. Clipping to `[0,1]` creates a truncated/saturated distribution near the endpoints and therefore violates the ideal unbounded Gaussian model in those regions.

### 7.2 Salt-and-Pepper impulse noise

With total impulse density `p`, a pixel is replaced by 0 with probability `p/2`, by 1 with probability `p/2`, and retained with probability `1-p`. For additive error `e=g-f`:

\[
 \mathbb{E}[e\mid f]=p(1/2-f),
\]

\[
 \operatorname{Var}(e\mid f)=\frac{p}{2}\left[f^2+(1-f)^2\right]-p^2(1/2-f)^2.
\]

The distribution is impulsive and generally not Gaussian. The implementation uses one spatial impulse mask per RGB pixel and replaces the whole pixel with black or white.

### 7.3 Speckle noise

\[
 g=f+fn=f(1+n),\qquad n\sim\mathcal{N}(0,\sigma^2).
\]

The conditional noise variance is `f^2 sigma^2`, so it depends on signal intensity. This is a multiplicative, signal-dependent model.

### 7.4 Poisson noise

For peak/count scale `P`:

\[
 g=\frac{\operatorname{Poisson}(fP)}{P},\qquad
 \mathbb{E}[g\mid f]=f,\quad
 \operatorname{Var}(g\mid f)=\frac{f}{P}.
\]

The variance depends on intensity. Lower P produces stronger shot noise.

### 7.5 Uniform additive noise

\[
 g=f+u,\qquad u\sim\mathcal{U}(-a,a),\qquad
 \mathbb{E}[u]=0,\quad \operatorname{Var}(u)=a^2/3.
\]

This is a short-bounded-tail additive model, useful for studying the behavior of mean-like estimators.

### 7.6 Mixed Gaussian and Salt-and-Pepper noise

The generator first forms an additive Gaussian-corrupted image and then replaces a fraction `p` of spatial pixels with black or white impulses. The mixture contains a continuous Gaussian component and extreme impulse values. Its local distribution can be multimodal and may violate the symmetry/unimodality assumptions used by simpler adaptive selectors. For additive error `e`, the pre-clipping conditional moments are:

\[
\mu_e=p(1/2-f),\qquad
\mathbb E[e^2]=(1-p)\sigma^2+\frac p2\left[f^2+(1-f)^2\right],
\]

\[
\operatorname{Var}(e\mid f)=\mathbb E[e^2]-\mu_e^2.
\]

For each model the generator stores an analytic conditional variance map before clipping. This map is used only in `oracle` mode. Post-clipping variance differs from the pre-clipping theoretical value.

## 9. Color-image extension

Each scalar filter is run once on R, once on G, and once on B. The three outputs are recombined into an RGB image. This is a channel-wise extension for colored images. It does not impose a joint RGB distance, a vector median, or a cross-channel covariance model. Therefore color artifacts and channel-dependent alpha maps should be inspected and discussed.

## 10. Quality and computational metrics

### Mean Squared Error

\[
 \mathrm{MSE}=\frac{1}{N_p}\sum_{x,y,c}(f-g_r)^2.
\]

Lower is better; it penalizes large pixel errors quadratically.

### Mean Absolute Error

\[
 \mathrm{MAE}=\frac{1}{N_p}\sum_{x,y,c}|f-g_r|.
\]

Lower is better; it measures average absolute reconstruction error.

### Peak Signal-to-Noise Ratio

For normalized images with data range 1:

\[
 \mathrm{PSNR}=10\log_{10}\left(\frac{1}{\mathrm{MSE}}\right)\;\mathrm{dB}.
\]

Higher is better. Identical images have infinite PSNR.

### Structural Similarity Index

SSIM compares luminance, contrast, and structure over local windows. The implementation uses the `scikit-image` RGB/channel-aware implementation with `data_range=1`. Higher is generally better. SSIM complements, but does not replace, MSE/PSNR or visual inspection.

### Runtime

Wall-clock time is measured around the filtering call. Runtime depends on processor, Python/library versions, image dimensions, window size, and batch size. Report the hardware/software environment when comparing times.

## 11. Experimental protocol

1. Start with clean RGB reference images.
2. Generate one noisy image for each condition and random seed.
3. Apply every algorithm to the same noisy realization (paired comparison).
4. Repeat with independent seeds.
5. Vary noise strength and window size systematically.
6. Report per-run metrics, then mean and standard deviation.
7. Analyze image quality and runtime together; do not claim one method is universally best from a single metric or image.
8. Report whether Taguchi used MAD-estimated variance or oracle variance.

## Reference

R. Öten and R. J. P. de Figueiredo, “Adaptive Alpha-Trimmed Mean Filters Under Deviations From Assumed Noise Model,” *IEEE Transactions on Image Processing*, vol. 13, no. 5, pp. 627–639, May 2004, doi: 10.1109/TIP.2003.821115.

A. Restrepo and A. C. Bovik, “Adaptive Trimmed Mean Filters for Image Restoration,” *IEEE Transactions on Acoustics, Speech, and Signal Processing*, vol. 36, no. 8, pp. 1326–1337, Aug. 1988, doi: 10.1109/29.1660.
