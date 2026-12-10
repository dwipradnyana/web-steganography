<script setup lang="ts">
// The back of the postcard, with an airmail border.
</script>

<template>
  <section class="airmail">
    <div class="tag" aria-hidden="true">AIR MAIL</div>
    <div class="inner"><slot /></div>
  </section>
</template>

<style scoped>
.airmail {
  position: relative;
  flex: 1 1 520px;
  min-width: 0;
  padding: 14px;
  background: var(--airmail);
  box-shadow: 0 22px 30px -14px rgba(20, 33, 61, 0.45);
}

.tag {
  position: absolute;
  top: -14px;
  left: 24px;
  padding: 2px 14px;
  background: var(--ink);
  color: #fff;
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 0.14em;
}

.inner {
  padding: 28px;
  background: #fff;
}

@media (max-width: 640px) {
  .airmail {
    flex-basis: 100%;
  }

  .inner {
    padding: 22px 18px 18px;
  }
}
</style>
