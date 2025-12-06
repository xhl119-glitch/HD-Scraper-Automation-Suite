import sys
import os
import time
import importlib  # 用于重载模块，确保第二次运行不报错
from multiprocessing import freeze_support

# =========================================================
#  导入子脚本
# =========================================================
try:
    import v1_hd_category_crawler as task1
    import v2_hd_url_harvester as task2
    import v3_hd_data_extractor as task3
    import v4_hd_order_tracker as task4
except ImportError as e:
    print(f"严重错误：找不到子脚本文件！\n{e}")
    input("按回车键退出...")
    sys.exit()


def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def print_banner():
    print("=" * 60)
    print("       Home Depot Automation Suite (Ultimate Pro)       ")
    print("       集采集与查单于一体的自动化工具箱                 ")
    print("=" * 60)


def main_menu():
    # === 核心逻辑：while True 死循环 ===
    # 只要用户不输入 Q，这个循环就会一直跑，软件就不会关
    while True:
        clear_screen()
        print_banner()
        print("\n请选择要执行的任务 (Select Task):")

        print("\n[1] 采集类目 (Category Crawler)")
        print("\n[2] 采集链接 (URL Harvester)")
        print("\n[3] 采集详情 (Data Extractor)")
        print("\n[4] 自动查单 (Order Tracker)")
        print("-" * 60)
        print("[Q] 退出软件 (Quit)")
        print("-" * 60)

        choice = input("请输入数字 (1-4) 或 Q: ").strip().lower()

        if choice == 'q':
            print("\n感谢使用，再见！")
            time.sleep(1)
            break  # 只有在这里，才会跳出循环，关闭软件

        # 定义一个任务映射，方便管理
        task_map = {
            '1': (task1, "类目采集"),
            '2': (task2, "链接采集"),
            '3': (task3, "详情采集"),
            '4': (task4, "自动查单")
        }

        if choice in task_map:
            module, name = task_map[choice]
            print(f"\n>>> 正在启动 [{name}]...\n")

            try:
                # 关键：重载模块。防止上次运行的变量残留影响这一次
                importlib.reload(module)

                # 运行任务
                module.main()

            except SystemExit:
                # 如果子脚本里不小心写了 sys.exit()，这里会接住它，不让软件关闭
                print(f"\n[提示] {name} 任务已结束。")
            except Exception as e:
                print(f"\n[出错] {name} 发生未知错误: {e}")

            # 任务跑完后，暂停一下，让用户看结果
            print("\n" + "-" * 40)
            input(f"[{name}] 任务完成！\n按【回车键 (Enter)】返回主菜单，继续其他操作...")

        else:
            print("\n[!] 输入无效，请重新输入。")
            time.sleep(1)


if __name__ == "__main__":
    freeze_support()
    try:
        main_menu()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f"程序崩溃: {e}")
        input("按回车退出")