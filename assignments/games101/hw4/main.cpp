#include <chrono>
#include <iostream>
#include <opencv2/opencv.hpp>

std::vector<cv::Point2f> control_points;

void mouse_handler(int event, int x, int y, int flags, void *userdata) 
{
    if (event == cv::EVENT_LBUTTONDOWN && control_points.size() < 4) 
    {
        std::cout << "Left button of the mouse is clicked - position (" << x << ", "
        << y << ")" << '\n';
        control_points.emplace_back(x, y);
    }     
}

void naive_bezier(const std::vector<cv::Point2f> &points, cv::Mat &window) 
{
    auto &p_0 = points[0];
    auto &p_1 = points[1];
    auto &p_2 = points[2];
    auto &p_3 = points[3];

    for (double t = 0.0; t <= 1.0; t += 0.001) 
    {
        auto point = std::pow(1 - t, 3) * p_0 + 3 * t * std::pow(1 - t, 2) * p_1 +
                 3 * std::pow(t, 2) * (1 - t) * p_2 + std::pow(t, 3) * p_3;

        window.at<cv::Vec3b>(point.y, point.x)[2] = 255;
    }
}

cv::Point2f recursive_bezier(const std::vector<cv::Point2f> &control_points, float t) 
{
    if (control_points.empty()) return {};
    std::vector<cv::Point2f> level = control_points;
    while (level.size() > 1) {
        for (std::size_t i = 0; i + 1 < level.size(); ++i) {
            level[i] = (1.0f - t) * level[i] + t * level[i + 1];
        }
        level.pop_back();
    }
    return level.front();
}

void bezier(const std::vector<cv::Point2f> &control_points, cv::Mat &window) 
{
    for (float t = 0.0f; t <= 1.0f; t += 0.001f) {
        const cv::Point2f point = recursive_bezier(control_points, t);
        const int min_x = std::max(0, static_cast<int>(std::floor(point.x)) - 1);
        const int max_x = std::min(window.cols - 1, static_cast<int>(std::ceil(point.x)) + 1);
        const int min_y = std::max(0, static_cast<int>(std::floor(point.y)) - 1);
        const int max_y = std::min(window.rows - 1, static_cast<int>(std::ceil(point.y)) + 1);
        for (int y = min_y; y <= max_y; ++y) {
            for (int x = min_x; x <= max_x; ++x) {
                const float distance = std::hypot(x + 0.5f - point.x, y + 0.5f - point.y);
                const float coverage = std::clamp(1.5f - distance, 0.0f, 1.0f);
                window.at<cv::Vec3b>(y, x)[1] = static_cast<unsigned char>(
                    std::max(window.at<cv::Vec3b>(y, x)[1], static_cast<unsigned char>(255.0f * coverage)));
            }
        }
    }
}

int main(int argc, char** argv) 
{
    cv::Mat window = cv::Mat(700, 700, CV_8UC3, cv::Scalar(0));
    cv::cvtColor(window, window, cv::COLOR_BGR2RGB);

    if (argc == 3 && std::string(argv[1]) == "--headless") {
        control_points = {{80.0f, 600.0f}, {190.0f, 70.0f}, {510.0f, 70.0f}, {620.0f, 600.0f}};
        for (const auto& point : control_points) cv::circle(window, point, 3, {255, 255, 255}, 3);
        naive_bezier(control_points, window);
        bezier(control_points, window);
        return cv::imwrite(argv[2], window) ? 0 : 1;
    }

    cv::namedWindow("Bezier Curve", cv::WINDOW_AUTOSIZE);

    cv::setMouseCallback("Bezier Curve", mouse_handler, nullptr);

    int key = -1;
    while (key != 27) 
    {
        for (auto &point : control_points) 
        {
            cv::circle(window, point, 3, {255, 255, 255}, 3);
        }

        if (control_points.size() == 4) 
        {
            naive_bezier(control_points, window);
            bezier(control_points, window);

            cv::imshow("Bezier Curve", window);
            cv::imwrite("my_bezier_curve.png", window);
            key = cv::waitKey(0);

            return 0;
        }

        cv::imshow("Bezier Curve", window);
        key = cv::waitKey(20);
    }

return 0;
}
