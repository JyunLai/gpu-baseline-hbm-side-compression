#include <cuda_fp16.h>
#include <cuda_runtime.h>

#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <vector>
#include <random>
#include <string>
#include <iostream>

#define CUDA_CHECK(call)                                                        \
  do {                                                                          \
    cudaError_t err = call;                                                     \
    if (err != cudaSuccess) {                                                   \
      fprintf(stderr, "CUDA error %s:%d: %s\n", __FILE__, __LINE__,             \
              cudaGetErrorString(err));                                         \
      std::exit(1);                                                             \
    }                                                                           \
  } while (0)

__global__ void embedding_lookup_kernel(
    const __half* __restrict__ embedding,
    const int* __restrict__ token_ids,
    __half* __restrict__ output,
    int seq_len,
    int hidden_dim) {

  long long idx = blockIdx.x * blockDim.x + threadIdx.x;
  long long total = (long long)seq_len * hidden_dim;

  if (idx < total) {
    int token = idx / hidden_dim;
    int dim = idx % hidden_dim;
    int token_id = token_ids[token];

    output[idx] = embedding[(long long)token_id * hidden_dim + dim];
  }
}

int get_arg_int(int argc, char** argv, const std::string& key, int default_val) {
  for (int i = 1; i + 1 < argc; i++) {
    if (std::string(argv[i]) == key) {
      return std::atoi(argv[i + 1]);
    }
  }
  return default_val;
}

int main(int argc, char** argv) {
  int vocab_size = get_arg_int(argc, argv, "--vocab-size", 49152);
  int hidden_dim = get_arg_int(argc, argv, "--hidden-dim", 576);
  int seq_len = get_arg_int(argc, argv, "--seq-len", 128);
  int seed = get_arg_int(argc, argv, "--seed", 0);
  int iters = get_arg_int(argc, argv, "--iters", 20);

  size_t embedding_elems = (size_t)vocab_size * hidden_dim;
  size_t output_elems = (size_t)seq_len * hidden_dim;

  size_t embedding_bytes = embedding_elems * sizeof(__half);
  size_t output_bytes = output_elems * sizeof(__half);
  size_t token_bytes = seq_len * sizeof(int);

  std::cout << "Embedding lookup FP16 baseline\n";
  std::cout << "  vocab_size:      " << vocab_size << "\n";
  std::cout << "  hidden_dim:      " << hidden_dim << "\n";
  std::cout << "  seq_len:         " << seq_len << "\n";
  std::cout << "  seed:            " << seed << "\n";
  std::cout << "  iters:           " << iters << "\n";
  std::cout << "  embedding bytes: " << embedding_bytes << "\n";
  std::cout << "  output bytes:    " << output_bytes << "\n";

  std::vector<int> h_token_ids(seq_len);
  std::mt19937 rng(seed);
  std::uniform_int_distribution<int> dist(0, vocab_size - 1);

  for (int i = 0; i < seq_len; i++) {
    h_token_ids[i] = dist(rng);
  }

  __half* d_embedding = nullptr;
  __half* d_output = nullptr;
  int* d_token_ids = nullptr;

  CUDA_CHECK(cudaMalloc(&d_embedding, embedding_bytes));
  CUDA_CHECK(cudaMalloc(&d_output, output_bytes));
  CUDA_CHECK(cudaMalloc(&d_token_ids, token_bytes));

  CUDA_CHECK(cudaMemset(d_embedding, 1, embedding_bytes));
  CUDA_CHECK(cudaMemset(d_output, 0, output_bytes));
  CUDA_CHECK(cudaMemcpy(d_token_ids, h_token_ids.data(), token_bytes, cudaMemcpyHostToDevice));

  int threads = 256;
  long long total_threads = (long long)seq_len * hidden_dim;
  int blocks = (int)((total_threads + threads - 1) / threads);

  // Warmup
  embedding_lookup_kernel<<<blocks, threads>>>(
      d_embedding, d_token_ids, d_output, seq_len, hidden_dim);
  CUDA_CHECK(cudaGetLastError());
  CUDA_CHECK(cudaDeviceSynchronize());

  cudaEvent_t start, stop;
  CUDA_CHECK(cudaEventCreate(&start));
  CUDA_CHECK(cudaEventCreate(&stop));

  CUDA_CHECK(cudaEventRecord(start));
  for (int i = 0; i < iters; i++) {
    embedding_lookup_kernel<<<blocks, threads>>>(
        d_embedding, d_token_ids, d_output, seq_len, hidden_dim);
  }
  CUDA_CHECK(cudaEventRecord(stop));
  CUDA_CHECK(cudaEventSynchronize(stop));

  float ms = 0.0f;
  CUDA_CHECK(cudaEventElapsedTime(&ms, start, stop));

  float avg_ms = ms / iters;

  __half h_check;
  CUDA_CHECK(cudaMemcpy(&h_check, d_output, sizeof(__half), cudaMemcpyDeviceToHost));

  std::cout << "  blocks:          " << blocks << "\n";
  std::cout << "  threads/block:   " << threads << "\n";
  std::cout << "  avg kernel ms:   " << avg_ms << "\n";
  std::cout << "  check:           " << __half2float(h_check) << "\n";

  CUDA_CHECK(cudaFree(d_embedding));
  CUDA_CHECK(cudaFree(d_output));
  CUDA_CHECK(cudaFree(d_token_ids));

  return 0;
}
