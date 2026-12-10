<script setup lang="ts">
import StampIcon from "./StampIcon.vue";
</script>

<template>
  <header>
    <RouterLink to="/" class="name"><StampIcon class="logo" small />Image Steganography</RouterLink>
    <nav aria-label="Main">
      <div class="tabs">
        <RouterLink to="/" class="tab">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <rect x="5" y="11" width="14" height="9" rx="2" />
            <path d="M8 11V8a4 4 0 0 1 8 0v3" />
          </svg>
          Hide
        </RouterLink>
        <RouterLink to="/read" class="tab">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <rect x="3" y="5" width="18" height="14" rx="2" />
            <path d="M3 7l9 6 9-6" />
          </svg>
          Read
        </RouterLink>
      </div>
    </nav>
  </header>
</template>

<style scoped>
header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 24px;
  width: 100%;
  max-width: 1120px;
  margin: 0 auto;
  padding: 20px 0;
}

.name {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  font-size: 20px;
  font-weight: 800;
  text-decoration: none;
}

.logo {
  width: 26px;
  transition: rotate 0.25s var(--ease);
}

.name:hover .logo {
  rotate: -8deg;
}

nav {
  padding: 5px;
  border-radius: 8px;
  background: repeating-linear-gradient(135deg, #d6362b 0 10px, #fff 10px 18px, #1f3f99 18px 28px, #fff 28px 36px);
  box-shadow: 0 8px 14px -8px rgba(20, 33, 61, 0.5);
}

.tabs {
  display: flex;
  gap: 4px;
  padding: 4px;
  border-radius: 4px;
  background: #fff;
}

.tab {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-height: 44px;
  padding: 0 20px;
  border-radius: 4px;
  font-weight: 600;
  text-decoration: none;
  transition:
    background-color 0.2s,
    color 0.2s;
}

.tab:hover {
  background: #f0e4c8;
}

.tab.router-link-exact-active {
  background: var(--ink);
  color: #fff;
}

.tab svg {
  width: 20px;
  height: 20px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2.2;
  stroke-linecap: round;
  stroke-linejoin: round;
}

@media (max-width: 640px) {
  nav {
    width: 100%;
  }

  .tab {
    flex: 1;
  }
}
</style>
