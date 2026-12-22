// 工作台 3D 预览使用的鞋款模型与配色信息。
// 注意：模型文件的来源与许可说明见 public/models/LICENSES.md。
export const SHOE_MODELS = [
  {
    id: 'classic',
    name: '经典板鞋',
    subtitle: 'COURT SNEAKER',
    file: '/models/shoe-variants.glb',
    credit: 'Shopify · CC BY 4.0',
    defaultVariant: 'beach',
    variants: [
      { id: 'midnight', label: 'Midnight · 午夜' },
      { id: 'beach', label: 'Beach · 沙滩' },
      { id: 'street', label: 'Street · 街头' },
    ],
  },
  {
    id: 'trainer',
    name: '轻量训练鞋',
    subtitle: 'LIGHT TRAINER',
    file: '/models/trainer.glb',
    credit: 'jeremy / Poly Pizza · CC BY 3.0',
  },
  {
    id: 'boots',
    name: '工装短靴',
    subtitle: 'UTILITY BOOTS',
    file: '/models/boots.glb',
    credit: 'Isa Lousberg / Poly Pizza · CC0',
  },
]
