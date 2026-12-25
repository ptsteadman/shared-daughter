// No model and no agent. Fixed fraction of each length is saved, prior to rounding.
// Enumerate a discrete uniform source of message lengths. Three independent links.
for (let budget of [80, 90, 94, 97, 98, 99, 100, 101, 102, 110]) {
  const lengths = Array.from({ length: 21 }, (_, i) => 80 + i);
  const success = (ratio) =>
    (lengths.filter((n) => Math.ceil(n * ratio) <= budget).length / lengths.length) ** 3;
  console.log(budget, success(1), success(0.872));
}
