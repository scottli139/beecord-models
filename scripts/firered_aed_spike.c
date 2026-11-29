#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "sherpa-onnx/c-api/c-api.h"

static double now_seconds(void) {
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

static const SherpaOnnxOfflineRecognizer *create_recognizer(
    const char *encoder, const char *decoder, const char *tokens, int threads) {
  SherpaOnnxOfflineRecognizerConfig config;
  memset(&config, 0, sizeof(config));
  config.feat_config.sample_rate = 16000;
  config.feat_config.feature_dim = 80;
  config.model_config.fire_red_asr.encoder = encoder;
  config.model_config.fire_red_asr.decoder = decoder;
  config.model_config.tokens = tokens;
  config.model_config.num_threads = threads;
  config.model_config.provider = "cpu";
  config.model_config.modeling_unit = "cjkchar";
  config.decoding_method = "greedy_search";
  return SherpaOnnxCreateOfflineRecognizer(&config);
}

static int run_direct(const char *encoder, const char *decoder, const char *tokens,
                      int threads, const char *wav) {
  const SherpaOnnxWave *wave = SherpaOnnxReadWave(wav);
  if (!wave) {
    fprintf(stderr, "failed to read wave: %s\n", wav);
    return 1;
  }
  if (wave->sample_rate != 16000) {
    fprintf(stderr, "expected 16000 Hz, got %d\n", wave->sample_rate);
    SherpaOnnxFreeWave(wave);
    return 1;
  }

  double started = now_seconds();
  const SherpaOnnxOfflineRecognizer *recognizer =
      create_recognizer(encoder, decoder, tokens, threads);
  if (!recognizer) {
    fprintf(stderr, "failed to create recognizer\n");
    SherpaOnnxFreeWave(wave);
    return 1;
  }
  printf("recognizer created in %.3f s\n", now_seconds() - started);

  const SherpaOnnxOfflineStream *stream = SherpaOnnxCreateOfflineStream(recognizer);
  if (!stream) {
    fprintf(stderr, "failed to create stream\n");
    SherpaOnnxDestroyOfflineRecognizer(recognizer);
    SherpaOnnxFreeWave(wave);
    return 1;
  }
  SherpaOnnxAcceptWaveformOffline(stream, wave->sample_rate, wave->samples,
                                  wave->num_samples);
  SherpaOnnxDecodeOfflineStream(recognizer, stream);
  const SherpaOnnxOfflineRecognizerResult *result =
      SherpaOnnxGetOfflineStreamResult(stream);
  if (!result || !result->text) {
    fprintf(stderr, "failed to get recognition result\n");
    SherpaOnnxDestroyOfflineRecognizerResult(result);
    SherpaOnnxDestroyOfflineStream(stream);
    SherpaOnnxDestroyOfflineRecognizer(recognizer);
    SherpaOnnxFreeWave(wave);
    return 1;
  }
  printf("{\"text\": \"%s\"}\n", result->text);

  SherpaOnnxDestroyOfflineRecognizerResult(result);
  SherpaOnnxDestroyOfflineStream(stream);
  SherpaOnnxDestroyOfflineRecognizer(recognizer);
  SherpaOnnxFreeWave(wave);
  return 0;
}

static int drain_vad(const SherpaOnnxOfflineRecognizer *recognizer,
                     const SherpaOnnxVoiceActivityDetector *vad) {
  while (!SherpaOnnxVoiceActivityDetectorEmpty(vad)) {
    const SherpaOnnxSpeechSegment *segment = SherpaOnnxVoiceActivityDetectorFront(vad);
    if (!segment || segment->start < 0 || segment->n <= 0) {
      SherpaOnnxDestroySpeechSegment(segment);
      SherpaOnnxVoiceActivityDetectorPop(vad);
      continue;
    }
    const SherpaOnnxOfflineStream *stream = SherpaOnnxCreateOfflineStream(recognizer);
    if (!stream) {
      SherpaOnnxDestroySpeechSegment(segment);
      SherpaOnnxVoiceActivityDetectorPop(vad);
      return -1;
    }
    SherpaOnnxAcceptWaveformOffline(stream, 16000, segment->samples, segment->n);
    SherpaOnnxDecodeOfflineStream(recognizer, stream);
    const SherpaOnnxOfflineRecognizerResult *result =
        SherpaOnnxGetOfflineStreamResult(stream);
    if (result && result->text) {
      printf("%.3f -- %.3f: %s\n", (double)segment->start / 16000.0,
             (double)(segment->start + segment->n) / 16000.0, result->text);
    }
    SherpaOnnxDestroyOfflineRecognizerResult(result);
    SherpaOnnxDestroyOfflineStream(stream);
    SherpaOnnxDestroySpeechSegment(segment);
    SherpaOnnxVoiceActivityDetectorPop(vad);
  }
  return 0;
}

static int run_vad(const char *encoder, const char *decoder, const char *tokens,
                   int threads, const char *vad_model, const char *wav) {
  const SherpaOnnxWave *wave = SherpaOnnxReadWave(wav);
  if (!wave) {
    fprintf(stderr, "failed to read wave: %s\n", wav);
    return 1;
  }
  if (wave->sample_rate != 16000) {
    fprintf(stderr, "expected 16000 Hz, got %d\n", wave->sample_rate);
    SherpaOnnxFreeWave(wave);
    return 1;
  }

  const SherpaOnnxOfflineRecognizer *recognizer =
      create_recognizer(encoder, decoder, tokens, threads);
  if (!recognizer) {
    fprintf(stderr, "failed to create recognizer\n");
    SherpaOnnxFreeWave(wave);
    return 1;
  }

  SherpaOnnxVadModelConfig config;
  memset(&config, 0, sizeof(config));
  config.silero_vad.model = vad_model;
  config.silero_vad.threshold = 0.5f;
  config.silero_vad.min_silence_duration = 0.5f;
  config.silero_vad.min_speech_duration = 0.25f;
  config.silero_vad.max_speech_duration = 20.0f;
  config.silero_vad.window_size = 512;
  config.sample_rate = 16000;
  config.num_threads = 1;
  config.provider = "cpu";
  const SherpaOnnxVoiceActivityDetector *vad =
      SherpaOnnxCreateVoiceActivityDetector(&config, 30.0f);
  if (!vad) {
    fprintf(stderr, "failed to create VAD\n");
    SherpaOnnxDestroyOfflineRecognizer(recognizer);
    SherpaOnnxFreeWave(wave);
    return 1;
  }
  printf("Recognizer created!\n");

  const int32_t window = 512;
  int32_t offset = 0;
  while (offset < wave->num_samples) {
    int32_t n = wave->num_samples - offset;
    if (n > window) {
      n = window;
    }
    SherpaOnnxVoiceActivityDetectorAcceptWaveform(vad, wave->samples + offset, n);
    if (drain_vad(recognizer, vad) != 0) {
      fprintf(stderr, "failed to decode VAD segment\n");
      SherpaOnnxDestroyVoiceActivityDetector(vad);
      SherpaOnnxDestroyOfflineRecognizer(recognizer);
      SherpaOnnxFreeWave(wave);
      return 1;
    }
    offset += n;
  }
  SherpaOnnxVoiceActivityDetectorFlush(vad);
  if (drain_vad(recognizer, vad) != 0) {
    fprintf(stderr, "failed to decode final VAD segment\n");
    SherpaOnnxDestroyVoiceActivityDetector(vad);
    SherpaOnnxDestroyOfflineRecognizer(recognizer);
    SherpaOnnxFreeWave(wave);
    return 1;
  }

  SherpaOnnxDestroyVoiceActivityDetector(vad);
  SherpaOnnxDestroyOfflineRecognizer(recognizer);
  SherpaOnnxFreeWave(wave);
  return 0;
}

int main(int argc, char *argv[]) {
  if (argc < 7) {
    fprintf(stderr,
            "usage: %s direct|vad <encoder> <decoder> <tokens> <threads> "
            "<wav> [vad-model]\n",
            argv[0]);
    return 2;
  }
  int threads = atoi(argv[5]);
  if (threads <= 0) {
    fprintf(stderr, "threads must be positive\n");
    return 2;
  }
  if (strcmp(argv[1], "direct") == 0 && argc == 7) {
    return run_direct(argv[2], argv[3], argv[4], threads, argv[6]);
  }
  if (strcmp(argv[1], "vad") == 0 && argc == 8) {
    return run_vad(argv[2], argv[3], argv[4], threads, argv[7], argv[6]);
  }
  fprintf(stderr, "invalid arguments\n");
  return 2;
}
