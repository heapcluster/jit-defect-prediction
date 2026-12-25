const PARAM_LABEL = {
  C: '正则化强度的倒数 C',
  max_iter: '最大迭代次数',
  max_depth: '最大深度',
  min_samples_split: '最小分裂样本',
  n_estimators: '基学习器数量',
  n_estimator: '基学习器数量',
  learning_rate: '学习率',
  num_leaves: '叶子数',
  kernel: '核函数',
  gamma: '核系数 γ',
  n_neighbors: '近邻数',
  weights: '权重',
  hidden_layers: '隐藏层',
  alpha: '正则化系数 α',
  dropout: '随机失活率',
  epochs: '训练轮数',
  batch_size: '批大小',
  n_d: '决策层宽度',
  n_a: '注意力层宽度'
}

export function paramLabel(key, algo) {
  if (key === 'C' && algo === 'svm') return '惩罚系数 C'
  if (key === 'n_estimators' && algo !== 'ada') return '树的数量'
  return PARAM_LABEL[key] || key
}

export function trainingStage(stage = '') {
  const algo = stage?.split(' ')[0]
  return stage?.replace(/\b([a-zA-Z_]+)(?==)/g, (_, key) => paramLabel(key, algo))
}
