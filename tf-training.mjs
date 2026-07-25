import { buildClassifier, buildGan } from "./tf-models.mjs";

function seededRandom(seed = 1) {
  let state = seed >>> 0;
  return () => {
    state = (state * 1664525 + 1013904223) >>> 0;
    return state / 4294967296;
  };
}

function gaussian(random) {
  const u = Math.max(random(), 1e-8);
  const v = Math.max(random(), 1e-8);
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}

function makeOptimizer(tf, name, learningRate) {
  if (name === "sgd") return tf.train.sgd(learningRate);
  if (name === "momentum") return tf.train.momentum(learningRate, 0.9);
  if (name === "rmsprop") return tf.train.rmsprop(learningRate);
  return tf.train.adam(learningRate);
}

function makeCnnArrays(count, seed) {
  const random = seededRandom(seed);
  const xs = new Float32Array(count * 8 * 8);
  const ys = new Float32Array(count);

  for (let sample = 0; sample < count; sample += 1) {
    const label = sample % 2;
    ys[sample] = label;
    const line = 2 + Math.floor(random() * 4);
    for (let y = 0; y < 8; y += 1) {
      for (let x = 0; x < 8; x += 1) {
        const onPattern = label === 0 ? Math.abs(x - line) <= 1 : Math.abs(y - line) <= 1;
        const noise = gaussian(random) * 0.12;
        xs[sample * 64 + y * 8 + x] = Math.max(0, Math.min(1, (onPattern ? 0.9 : 0.08) + noise));
      }
    }
  }
  return { xs, ys };
}

function makeRnnArrays(count, seed) {
  const random = seededRandom(seed);
  const xs = new Float32Array(count * 12);
  const ys = new Float32Array(count);

  for (let sample = 0; sample < count; sample += 1) {
    const label = sample % 2;
    ys[sample] = label;
    const start = random() * 0.5 - 0.25;
    const slope = label === 1 ? 0.07 : -0.07;
    for (let step = 0; step < 12; step += 1) {
      xs[sample * 12 + step] = start + slope * step + gaussian(random) * 0.08;
    }
  }
  return { xs, ys };
}

function shuffleTensorArrays(data, inputShape, seed) {
  const count = data.count;
  const inputSize = inputShape.reduce((product, value) => product * value, 1);
  if (data.xs.length !== count * inputSize || data.ys.length !== count) {
    throw new Error("Uploaded tensor data shape does not match its sample count");
  }
  const random = seededRandom(seed);
  const indices = Array.from({ length: count }, (_, index) => index);
  for (let index = count - 1; index > 0; index -= 1) {
    const target = Math.floor(random() * (index + 1));
    [indices[index], indices[target]] = [indices[target], indices[index]];
  }
  const xs = new Float32Array(data.xs.length);
  const ys = new Float32Array(count);
  indices.forEach((sourceIndex, targetIndex) => {
    const sourceOffset = sourceIndex * inputSize;
    const targetOffset = targetIndex * inputSize;
    xs.set(data.xs.slice(sourceOffset, sourceOffset + inputSize), targetOffset);
    ys[targetIndex] = data.ys[sourceIndex];
  });
  return { xs, ys };
}

function splitTensorDataset(
  tf,
  family,
  count,
  seed,
  validationRatio = 0.2,
  datasetData = null,
  inputShapeOverride = null,
) {
  const inputShape = inputShapeOverride ??
    (family === "cnn" ? [8, 8, 1] : [12, 1]);
  if (datasetData?.splits) {
    const toTensors = (split, name) => {
      if (!split || split.count < 1) {
        if (name === "test") return null;
        throw new Error(`${name} split must contain at least one sample`);
      }
      const inputSize = inputShape.reduce((product, value) => product * value, 1);
      if (split.xs.length !== split.count * inputSize || split.ys.length !== split.count) {
        throw new Error(`${name} split shape does not match its sample count`);
      }
      return {
        xs: tf.tensor(split.xs, [split.count, ...inputShape]),
        ys: tf.tensor2d(split.ys, [split.count, 1]),
      };
    };
    const train = toTensors(datasetData.splits.train, "train");
    const validation = toTensors(datasetData.splits.validation, "validation");
    const test = toTensors(datasetData.splits.test, "test");
    return {
      trainXs: train.xs,
      trainYs: train.ys,
      validationXs: validation.xs,
      validationYs: validation.ys,
      testXs: test?.xs ?? null,
      testYs: test?.ys ?? null,
    };
  }
  let data;
  if (datasetData) {
    count = datasetData.count;
    data = shuffleTensorArrays(datasetData, inputShape, seed);
  } else {
    data = family === "cnn"
      ? makeCnnArrays(count, seed)
      : makeRnnArrays(count, seed);
  }
  const validationCount = Math.min(
    count - 1,
    Math.max(1, Math.floor(count * validationRatio)),
  );
  const trainCount = count - validationCount;
  const fullXs = tf.tensor(data.xs, [count, ...inputShape]);
  const fullYs = tf.tensor2d(data.ys, [count, 1]);
  const trainXs = fullXs.slice([0, ...Array(fullXs.rank - 1).fill(0)], [trainCount, ...fullXs.shape.slice(1)]);
  const validationXs = fullXs.slice(
    [trainCount, ...Array(fullXs.rank - 1).fill(0)],
    [validationCount, ...fullXs.shape.slice(1)],
  );
  const trainYs = fullYs.slice([0, 0], [trainCount, 1]);
  const validationYs = fullYs.slice([trainCount, 0], [validationCount, 1]);
  fullXs.dispose();
  fullYs.dispose();
  return { trainXs, trainYs, validationXs, validationYs };
}

function activationStats(values) {
  if (!values.length) {
    return {
      min: 0,
      max: 0,
      mean: 0,
      standardDeviation: 0,
      zeroRatio: 1,
    };
  }
  let min = Infinity;
  let max = -Infinity;
  let sum = 0;
  let zeroCount = 0;
  for (const value of values) {
    min = Math.min(min, value);
    max = Math.max(max, value);
    sum += value;
    if (Math.abs(value) < 1e-6) zeroCount += 1;
  }
  const mean = sum / values.length;
  let variance = 0;
  for (const value of values) variance += (value - mean) ** 2;
  return {
    min,
    max,
    mean,
    standardDeviation: Math.sqrt(variance / values.length),
    zeroRatio: zeroCount / values.length,
  };
}

function traceSequentialModel(model, inputTensor) {
  let current = inputTensor;
  const layers = [];
  for (const layer of model.layers) {
    current = layer.apply(current, { training: false });
    if (Array.isArray(current)) {
      [current] = current;
    }
    const values = Array.from(current.dataSync());
    layers.push({
      name: layer.name,
      type: layer.getClassName?.() ?? layer.constructor?.name ?? "Layer",
      shape: current.shape.slice(1),
      values,
      stats: activationStats(values),
    });
  }
  return layers;
}

export class TfClassifierSession {
  constructor(tf, family, layers, config = {}) {
    const {
      model,
      datasetData = null,
      inputShape = null,
      validationRatio = 0.2,
      ...trainingConfig
    } = config;
    this.tf = tf;
    this.family = family;
    this.layers = layers;
    this.inputShape = inputShape ??
      datasetData?.inputShape ??
      (family === "cnn" ? [8, 8, 1] : [12, 1]);
    this.config = {
      count: datasetData?.count ?? 160,
      optimizer: "adam",
      learningRate: 0.01,
      batchSize: 24,
      seed: 91,
      validationRatio,
      ...trainingConfig,
    };
    this.model = model ?? buildClassifier(tf, family, layers, this.inputShape);
    this.data = splitTensorDataset(
      tf,
      family,
      this.config.count,
      this.config.seed,
      this.config.validationRatio,
      datasetData,
      this.inputShape,
    );
    this.history = [];
    this.epoch = 0;
    this.busy = false;
    this.disposed = false;
    this.disposeRequested = false;
    this.activationCache = null;
    this.compile();
  }

  compile() {
    this.optimizer?.dispose?.();
    this.optimizer = makeOptimizer(this.tf, this.config.optimizer, this.config.learningRate);
    this.model.compile({
      optimizer: this.optimizer,
      loss: "binaryCrossentropy",
      metrics: ["accuracy"],
    });
  }

  updateConfig(nextConfig) {
    const shouldCompile =
      (nextConfig.optimizer !== undefined && nextConfig.optimizer !== this.config.optimizer) ||
      (
        nextConfig.learningRate !== undefined &&
        nextConfig.learningRate !== this.config.learningRate
      );
    this.config = { ...this.config, ...nextConfig };
    if (shouldCompile) this.compile();
  }

  async step(epochCount = 1) {
    if (this.busy || this.disposed || this.disposeRequested) return;
    this.busy = true;
    try {
      const result = await this.model.fit(this.data.trainXs, this.data.trainYs, {
        epochs: epochCount,
        batchSize: Math.min(this.config.batchSize, this.data.trainXs.shape[0]),
        validationData: [this.data.validationXs, this.data.validationYs],
        shuffle: true,
        verbose: 0,
      });
      for (let index = 0; index < result.epoch.length; index += 1) {
        this.epoch += 1;
        this.history.push({
          epoch: this.epoch,
          trainLoss: result.history.loss[index],
          validationLoss: result.history.val_loss[index],
          trainAccuracy: result.history.acc?.[index] ?? result.history.accuracy?.[index] ?? 0,
          validationAccuracy:
            result.history.val_acc?.[index] ?? result.history.val_accuracy?.[index] ?? 0,
        });
      }
    } finally {
      this.busy = false;
      if (this.disposeRequested) this.disposeResources();
    }
  }

  metrics() {
    return this.history[this.history.length - 1] ?? {
      epoch: 0,
      trainLoss: NaN,
      validationLoss: NaN,
      trainAccuracy: NaN,
      validationAccuracy: NaN,
    };
  }

  probeCount() {
    return this.data.validationXs.shape[0];
  }

  activationSnapshot(sampleIndex = 0) {
    const count = this.probeCount();
    const normalizedIndex = Math.max(
      0,
      Math.min(count - 1, Math.floor(Number(sampleIndex) || 0)),
    );
    const cacheKey = `${this.epoch}:${normalizedIndex}`;
    if (this.activationCache?.key === cacheKey) {
      return this.activationCache.snapshot;
    }
    const snapshot = this.tf.tidy(() => {
      const offsets = [
        normalizedIndex,
        ...Array(this.data.validationXs.rank - 1).fill(0),
      ];
      const sizes = [1, ...this.data.validationXs.shape.slice(1)];
      const sample = this.data.validationXs.slice(offsets, sizes);
      const targetTensor = this.data.validationYs.slice(
        [normalizedIndex, 0],
        [1, 1],
      );
      const inputValues = Array.from(sample.dataSync());
      const layers = traceSequentialModel(this.model, sample);
      return {
        family: this.family,
        epoch: this.epoch,
        sampleIndex: normalizedIndex,
        sampleCount: count,
        input: {
          shape: this.inputShape.slice(),
          values: inputValues,
          stats: activationStats(inputValues),
        },
        target: targetTensor.dataSync()[0],
        prediction: layers.at(-1)?.values[0] ?? NaN,
        layers,
      };
    });
    this.activationCache = { key: cacheKey, snapshot };
    return snapshot;
  }

  disposeResources() {
    if (this.disposed) return;
    this.disposed = true;
    this.model.dispose();
    this.optimizer?.dispose?.();
    this.activationCache = null;
    for (const tensor of Object.values(this.data)) tensor?.dispose?.();
  }

  dispose() {
    if (this.busy) {
      this.disposeRequested = true;
      return;
    }
    this.disposeResources();
  }
}

function sampleRealPoints(tf, count, seedOffset = 0) {
  const random = seededRandom(313 + seedOffset);
  const values = new Float32Array(count * 2);
  for (let index = 0; index < count; index += 1) {
    const angle = random() * Math.PI * 2;
    const radius = 0.65 + gaussian(random) * 0.05;
    values[index * 2] = Math.cos(angle) * radius;
    values[index * 2 + 1] = Math.sin(angle) * radius;
  }
  return tf.tensor2d(values, [count, 2]);
}

function fixedGanNoise(sampleIndex) {
  const index = Math.max(0, Math.floor(Number(sampleIndex) || 0));
  return Array.from({ length: 4 }, (_, offset) =>
    Math.sin((index + 1) * (offset + 1) * 1.618),
  );
}

export class GanTrainingSession {
  constructor(tf, branches, config = {}) {
    const { models, ...trainingConfig } = config;
    this.tf = tf;
    this.config = {
      optimizer: "adam",
      learningRate: 0.002,
      batchSize: 32,
      ...trainingConfig,
    };
    const compiledModels = models ?? buildGan(tf, branches);
    this.generator = compiledModels.generator;
    this.discriminator = compiledModels.discriminator;
    this.history = [];
    this.epoch = 0;
    this.busy = false;
    this.activationCache = null;
    this.compile();
  }

  compile() {
    this.generatorOptimizer?.dispose?.();
    this.discriminatorOptimizer?.dispose?.();
    this.generatorOptimizer = makeOptimizer(
      this.tf,
      this.config.optimizer,
      this.config.learningRate,
    );
    this.discriminatorOptimizer = makeOptimizer(
      this.tf,
      this.config.optimizer,
      this.config.learningRate,
    );
  }

  updateConfig(nextConfig) {
    const shouldCompile =
      (nextConfig.optimizer !== undefined && nextConfig.optimizer !== this.config.optimizer) ||
      (
        nextConfig.learningRate !== undefined &&
        nextConfig.learningRate !== this.config.learningRate
      );
    this.config = { ...this.config, ...nextConfig };
    if (shouldCompile) this.compile();
  }

  async step(stepCount = 1) {
    if (this.busy) return;
    this.busy = true;
    try {
      for (let step = 0; step < stepCount; step += 1) {
        const batchSize = this.config.batchSize;
        const discriminatorVariables = this.discriminator.trainableWeights.map((weight) => weight.val);
        const generatorVariables = this.generator.trainableWeights.map((weight) => weight.val);

        const discriminatorLoss = this.discriminatorOptimizer.minimize(() =>
          this.tf.tidy(() => {
            const real = sampleRealPoints(this.tf, batchSize, this.epoch + step);
            const noise = this.tf.randomNormal([batchSize, 4]);
            const fake = this.generator.apply(noise);
            const realPrediction = this.discriminator.apply(real);
            const fakePrediction = this.discriminator.apply(fake);
            const realLoss = this.tf.losses.logLoss(this.tf.onesLike(realPrediction), realPrediction);
            const fakeLoss = this.tf.losses.logLoss(this.tf.zerosLike(fakePrediction), fakePrediction);
            return realLoss.add(fakeLoss);
          }), true, discriminatorVariables);

        const generatorLoss = this.generatorOptimizer.minimize(() =>
          this.tf.tidy(() => {
            const noise = this.tf.randomNormal([batchSize, 4]);
            const fake = this.generator.apply(noise);
            const prediction = this.discriminator.apply(fake);
            return this.tf.losses.logLoss(this.tf.onesLike(prediction), prediction);
          }), true, generatorVariables);

        const discriminatorValue = discriminatorLoss.dataSync()[0];
        const generatorValue = generatorLoss.dataSync()[0];
        discriminatorLoss.dispose();
        generatorLoss.dispose();
        this.epoch += 1;
        this.history.push({
          epoch: this.epoch,
          trainLoss: generatorValue,
          validationLoss: discriminatorValue,
          trainAccuracy: NaN,
          validationAccuracy: NaN,
        });
      }
    } finally {
      this.busy = false;
    }
  }

  metrics() {
    return this.history[this.history.length - 1] ?? {
      epoch: 0,
      trainLoss: NaN,
      validationLoss: NaN,
      trainAccuracy: NaN,
      validationAccuracy: NaN,
    };
  }

  generatedPoints(count = 120) {
    return this.tf.tidy(() => {
      const points = this.generator.predict(this.tf.randomNormal([count, 4]));
      return points.arraySync();
    });
  }

  probeCount() {
    return 16;
  }

  activationSnapshot(branch = "generator", sampleIndex = 0) {
    const selectedBranch = branch === "discriminator"
      ? "discriminator"
      : "generator";
    const normalizedIndex = Math.max(
      0,
      Math.min(this.probeCount() - 1, Math.floor(Number(sampleIndex) || 0)),
    );
    const cacheKey = `${this.epoch}:${selectedBranch}:${normalizedIndex}`;
    if (this.activationCache?.key === cacheKey) {
      return this.activationCache.snapshot;
    }
    const snapshot = this.tf.tidy(() => {
      const noiseValues = fixedGanNoise(normalizedIndex);
      const noise = this.tf.tensor2d(noiseValues, [1, 4]);
      let model = this.generator;
      let inputTensor = noise;
      let inputValues = noiseValues;
      let inputShape = [4];
      if (selectedBranch === "discriminator") {
        const generated = this.generator.predict(noise);
        inputValues = Array.from(generated.dataSync());
        inputTensor = generated;
        inputShape = [2];
        model = this.discriminator;
      }
      const layers = traceSequentialModel(model, inputTensor);
      return {
        family: "gan",
        branch: selectedBranch,
        epoch: this.epoch,
        sampleIndex: normalizedIndex,
        sampleCount: this.probeCount(),
        noise: noiseValues,
        input: {
          shape: inputShape,
          values: inputValues,
          stats: activationStats(inputValues),
        },
        target: selectedBranch === "discriminator" ? 0 : null,
        prediction: layers.at(-1)?.values[0] ?? NaN,
        layers,
      };
    });
    this.activationCache = { key: cacheKey, snapshot };
    return snapshot;
  }

  dispose() {
    this.generator.dispose();
    this.discriminator.dispose();
    this.generatorOptimizer?.dispose?.();
    this.discriminatorOptimizer?.dispose?.();
    this.activationCache = null;
  }
}
