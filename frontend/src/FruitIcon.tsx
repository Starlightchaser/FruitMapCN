const assets = import.meta.glob<string>('./assets/fruit-icons/*.svg', {
  eager: true,
  query: '?url',
  import: 'default',
});
const icons: Record<string, string> = {
  枣: 'jujube',
  苹果: 'apple',
  梨: 'pear',
  桃: 'peach',
  葡萄: 'grape',
  樱桃: 'cherry',
  草莓: 'strawberry',
  柑橘: 'citrus',
  甜瓜: 'melon',
  西瓜: 'watermelon',
  香蕉: 'banana',
  芒果: 'mango',
  菠萝: 'pineapple',
  蓝莓: 'blueberry',
  猕猴桃: 'kiwi',
  牛油果: 'avocado',
  橄榄: 'olive',
  柿: 'persimmon',
  无花果: 'fig',
  枇杷: 'loquat',
  李: 'plum',
  杏: 'apricot',
  石榴: 'pomegranate',
  火龙果: 'dragonfruit',
  百香果: 'passionfruit',
  龙眼: 'longan',
  荔枝: 'lychee',
  山楂: 'hawthorn',
  余甘子: 'gooseberry',
  人参果: 'pepino',
  梅: 'green-plum',
  杨梅: 'bayberry',
  桑葚: 'mulberry',
  覆盆子: 'raspberry',
  黑莓: 'blackberry',
};
export function fruitIconUrl(category: string): string | undefined {
  return assets[`./assets/fruit-icons/${icons[category]}.svg`];
}
export function FruitIcon({
  category,
  className = 'fruit-symbol',
}: {
  category: string;
  className?: string;
}) {
  const src = fruitIconUrl(category);
  return src ? (
    <span className={className} aria-hidden>
      <img src={src} alt="" width="44" height="44" />
    </span>
  ) : (
    <span className={`${className} fruit-symbol-empty`} aria-hidden>
      {category.slice(0, 2)}
    </span>
  );
}
